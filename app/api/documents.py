import os
import uuid
import aiofiles
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.config import settings
from app.database import get_db
from app.models.models import User, Document, DocumentType, DocumentStatus, ConversationDocument
from app.models.schemas import DocumentResponse, DocumentWithContent
from app.core.security import get_current_active_user
from app.services.document_processor import process_document

router = APIRouter()


def get_document_type(filename: str) -> Optional[DocumentType]:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else None
    type_map = {
        "pdf": DocumentType.PDF,
        "docx": DocumentType.DOCX,
        "xlsx": DocumentType.XLSX,
        "xls": DocumentType.XLS,
        "csv": DocumentType.CSV,
        "txt": DocumentType.TXT,
    }
    return type_map.get(ext)


def is_allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[-1].lower()
    allowed = settings.ALLOWED_EXTENSIONS.split(",")
    return ext in allowed


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文件名不能为空"
        )
    
    if not is_allowed_file(file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型，允许的类型: {settings.ALLOWED_EXTENSIONS}"
        )
    
    content = await file.read()
    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"文件大小超过限制 ({settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB)"
        )
    
    document_type = get_document_type(file.filename)
    file_ext = file.filename.rsplit(".", 1)[-1].lower()
    stored_filename = f"{uuid.uuid4()}.{file_ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, stored_filename)
    
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)
    
    document = Document(
        user_id=current_user.id,
        filename=stored_filename,
        original_filename=file.filename,
        file_path=file_path,
        file_size=len(content),
        file_type=document_type,
        mime_type=file.content_type,
        status=DocumentStatus.PENDING
    )
    
    db.add(document)
    await db.commit()
    await db.refresh(document)
    
    background_tasks.add_task(process_document, document.id, db)
    
    return DocumentResponse.model_validate(document)


@router.get("/", response_model=List[DocumentResponse])
async def list_documents(
    status_filter: Optional[DocumentStatus] = Query(None, alias="status"),
    file_type: Optional[DocumentType] = Query(None, alias="type"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Document).where(Document.user_id == current_user.id)
    
    if status_filter:
        query = query.where(Document.status == status_filter)
    if file_type:
        query = query.where(Document.file_type == file_type)
    
    query = query.order_by(Document.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    documents = result.scalars().all()
    
    return [DocumentResponse.model_validate(d) for d in documents]


@router.get("/{document_id}", response_model=DocumentWithContent)
async def get_document(
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Document).where(
            and_(
                Document.id == document_id,
                Document.user_id == current_user.id
            )
        )
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    return DocumentWithContent.model_validate(document)


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Document).where(
            and_(
                Document.id == document_id,
                Document.user_id == current_user.id
            )
        )
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    await db.delete(document)
    await db.commit()
    
    return {"message": "文档已删除"}


@router.post("/{document_id}/reprocess")
async def reprocess_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Document).where(
            and_(
                Document.id == document_id,
                Document.user_id == current_user.id
            )
        )
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    document.status = DocumentStatus.PENDING
    document.error_message = None
    await db.commit()
    
    background_tasks.add_task(process_document, document.id, db)
    
    return {"message": "文档正在重新处理"}


@router.post("/{document_id}/attach/{conversation_id}")
async def attach_document_to_conversation(
    document_id: str,
    conversation_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    from app.models.models import Conversation
    
    doc_result = await db.execute(
        select(Document).where(
            and_(
                Document.id == document_id,
                Document.user_id == current_user.id
            )
        )
    )
    document = doc_result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="文档不存在"
        )
    
    conv_result = await db.execute(
        select(Conversation).where(
            and_(
                Conversation.id == conversation_id,
                Conversation.user_id == current_user.id
            )
        )
    )
    conversation = conv_result.scalar_one_or_none()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="对话不存在"
        )
    
    existing = await db.execute(
        select(ConversationDocument).where(
            and_(
                ConversationDocument.document_id == document_id,
                ConversationDocument.conversation_id == conversation_id
            )
        )
    )
    if existing.scalar_one_or_none():
        return {"message": "文档已关联到此对话"}
    
    association = ConversationDocument(
        document_id=document_id,
        conversation_id=conversation_id
    )
    db.add(association)
    await db.commit()
    
    return {"message": "文档已关联到对话"}


@router.delete("/{document_id}/detach/{conversation_id}")
async def detach_document_from_conversation(
    document_id: str,
    conversation_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ConversationDocument).where(
            and_(
                ConversationDocument.document_id == document_id,
                ConversationDocument.conversation_id == conversation_id
            )
        )
    )
    association = result.scalar_one_or_none()
    
    if not association:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="关联不存在"
        )
    
    await db.delete(association)
    await db.commit()
    
    return {"message": "文档已从对话中移除"}
