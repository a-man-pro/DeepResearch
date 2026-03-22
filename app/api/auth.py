import secrets
from datetime import datetime, timedelta
from typing import Optional
import httpx
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import settings
from app.database import get_db
from app.models.models import User, UserSession, UserRole
from app.models.schemas import (
    Token, LoginRequest, RefreshTokenRequest, UserResponse,
    OAuth2AuthorizeRequest, OAuth2CallbackRequest, UserCreate
)
from app.core.security import (
    verify_password, get_password_hash, create_access_token,
    create_refresh_token, decode_token, get_current_active_user
)

router = APIRouter()


async def create_user_session(
    db: AsyncSession,
    user: User,
    request: Request,
    expires_delta: timedelta = None
) -> UserSession:
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    session_token = secrets.token_urlsafe(32)
    refresh_token = secrets.token_urlsafe(32)
    
    session = UserSession(
        user_id=user.id,
        session_token=session_token,
        refresh_token=refresh_token,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
        expires_at=datetime.utcnow() + expires_delta
    )
    
    db.add(session)
    user.last_login_at = datetime.utcnow()
    await db.commit()
    await db.refresh(session)
    
    return session


@router.post("/login", response_model=Token)
async def login(
    request: Request,
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(User).where(
            (User.username == login_data.username) | (User.email == login_data.username)
        )
    )
    user = result.scalar_one_or_none()
    
    if not user or not user.hashed_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not verify_password(login_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    if not user.is_active:
        raise HTTPException(status_code=400, detail="用户已被禁用")
    
    session = await create_user_session(db, user, request)
    
    access_token = create_access_token(
        data={"sub": user.id},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    refresh_token = create_refresh_token(data={"sub": user.id})
    
    return Token(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    request: Request,
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
):
    payload = decode_token(refresh_data.refresh_token)
    
    if not payload or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="无效的刷新令牌"
        )
    
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户不存在或已被禁用"
        )
    
    session = await create_user_session(db, user, request)
    
    access_token = create_access_token(
        data={"sub": user.id},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    new_refresh_token = create_refresh_token(data={"sub": user.id})
    
    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    )


@router.post("/logout")
async def logout(
    request: Request,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        token = auth_header.split(" ")[1]
        result = await db.execute(
            select(UserSession).where(UserSession.user_id == current_user.id)
        )
        sessions = result.scalars().all()
        for session in sessions:
            session.is_active = False
        await db.commit()
    
    return {"message": "已成功登出"}


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_active_user)
):
    return UserResponse.model_validate(current_user)


@router.get("/sso/authorize")
async def sso_authorize(
    request: OAuth2AuthorizeRequest = Depends()
):
    if not settings.SSO_ENABLED or not settings.OAUTH2_AUTHORIZATION_URL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SSO未启用"
        )
    
    state = request.state or secrets.token_urlsafe(16)
    redirect_uri = request.redirect_uri or settings.OAUTH2_REDIRECT_URI
    
    params = {
        "client_id": settings.OAUTH2_CLIENT_ID,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "state": state,
        "scope": "openid profile email"
    }
    
    query_string = "&".join(f"{k}={v}" for k, v in params.items())
    authorize_url = f"{settings.OAUTH2_AUTHORIZATION_URL}?{query_string}"
    
    return {"authorize_url": authorize_url, "state": state}


@router.get("/sso/callback")
async def sso_callback(
    code: str,
    state: Optional[str] = None,
    error: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    if error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"SSO授权失败: {error}"
        )
    
    if not settings.OAUTH2_TOKEN_URL:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="SSO配置错误"
        )
    
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            settings.OAUTH2_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.OAUTH2_REDIRECT_URI,
                "client_id": settings.OAUTH2_CLIENT_ID,
                "client_secret": settings.OAUTH2_CLIENT_SECRET,
            }
        )
        
        if token_response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="获取访问令牌失败"
            )
        
        token_data = token_response.json()
        access_token = token_data.get("access_token")
        
        userinfo_response = await client.get(
            settings.OAUTH2_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token}"}
        )
        
        if userinfo_response.status_code != 200:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="获取用户信息失败"
            )
        
        userinfo = userinfo_response.json()
    
    sso_id = userinfo.get("sub") or userinfo.get("id")
    email = userinfo.get("email")
    name = userinfo.get("name") or userinfo.get("preferred_username") or email
    
    result = await db.execute(
        select(User).where(User.sso_id == sso_id)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        result = await db.execute(select(User).where(User.email == email))
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            existing_user.sso_id = sso_id
            existing_user.sso_provider = settings.SSO_PROVIDER
            user = existing_user
        else:
            user = User(
                username=name,
                email=email,
                full_name=name,
                sso_id=sso_id,
                sso_provider=settings.SSO_PROVIDER,
                role=UserRole.VIEWER,
                hashed_password=None
            )
            db.add(user)
    
    user.last_login_at = datetime.utcnow()
    await db.commit()
    await db.refresh(user)
    
    app_access_token = create_access_token(data={"sub": user.id})
    app_refresh_token = create_refresh_token(data={"sub": user.id})
    
    frontend_url = f"/static/index.html?access_token={app_access_token}&refresh_token={app_refresh_token}"
    return RedirectResponse(url=frontend_url)


@router.post("/register", response_model=UserResponse)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(User).where(
            (User.username == user_data.username) | (User.email == user_data.email)
        )
    )
    existing_user = result.scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名或邮箱已存在"
        )
    
    user = User(
        username=user_data.username,
        email=user_data.email,
        full_name=user_data.full_name,
        department=user_data.department,
        hashed_password=get_password_hash(user_data.password),
        role=UserRole.VIEWER
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    return UserResponse.model_validate(user)
