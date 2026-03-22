from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from app.models.models import UserRole, MessageRole, DocumentType, DocumentStatus


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    full_name: Optional[str] = None
    department: Optional[str] = None


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    department: Optional[str] = None
    avatar_url: Optional[str] = None


class UserResponse(UserBase):
    id: str
    role: UserRole
    is_active: bool
    avatar_url: Optional[str] = None
    created_at: datetime
    last_login_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserSessionBase(BaseModel):
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    device_info: Optional[dict] = None


class UserSessionResponse(UserSessionBase):
    id: str
    user_id: str
    is_active: bool
    created_at: datetime
    expires_at: datetime
    last_activity_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class TokenPayload(BaseModel):
    sub: str
    exp: datetime
    iat: datetime
    type: str = "access"


class LoginRequest(BaseModel):
    username: str
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class ConversationBase(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None


class ConversationCreate(ConversationBase):
    pass


class ConversationUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    is_archived: Optional[bool] = None
    is_starred: Optional[bool] = None


class ConversationResponse(ConversationBase):
    id: str
    user_id: str
    is_archived: bool
    is_starred: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class ConversationWithMessages(ConversationResponse):
    messages: List["MessageResponse"] = []


class MessageBase(BaseModel):
    content: str


class MessageCreate(MessageBase):
    pass


class MessageResponse(MessageBase):
    id: str
    conversation_id: str
    role: MessageRole
    tokens_used: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    conversation_id: Optional[str] = None
    message: str
    document_ids: Optional[List[str]] = None
    stream: bool = False


class ChatResponse(BaseModel):
    conversation_id: str
    message: MessageResponse
    suggested_questions: Optional[List[str]] = None


class DocumentBase(BaseModel):
    original_filename: str


class DocumentResponse(DocumentBase):
    id: str
    user_id: str
    filename: str
    file_size: int
    file_type: DocumentType
    status: DocumentStatus
    created_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DocumentWithContent(DocumentResponse):
    extracted_text: Optional[str] = None
    structured_data: Optional[dict] = None
    analysis_result: Optional[dict] = None


class AnalysisRequest(BaseModel):
    document_id: str
    analysis_type: str = "general"
    custom_prompt: Optional[str] = None


class AnalysisResponse(BaseModel):
    document_id: str
    analysis_type: str
    summary: str
    key_insights: List[str]
    recommendations: List[str]
    data_points: Optional[dict] = None
    created_at: datetime


class OAuth2AuthorizeRequest(BaseModel):
    redirect_uri: Optional[str] = None
    state: Optional[str] = None


class OAuth2CallbackRequest(BaseModel):
    code: str
    state: Optional[str] = None


ConversationWithMessages.model_rebuild()
