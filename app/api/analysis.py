import json
from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.models import User, Document, DocumentStatus, Conversation, Message, MessageRole
from app.models.schemas import AnalysisRequest, AnalysisResponse, ChatRequest, ChatResponse, MessageResponse
from app.core.security import get_current_active_user
from app.services.ai_service import AIService, TheaterReportAnalyzer

router = APIRouter()


THEATER_ANALYSIS_PROMPT = """你是一位专业的剧场市场分析专家。请分析以下剧场报表数据，为市场部门提供有价值的洞察和建议。

报表数据：
{document_content}

请从以下几个维度进行分析：
1. 票房分析：票房收入趋势、上座率、票价分布
2. 观众分析：观众画像、购票行为、消费偏好
3. 节目分析：不同类型演出的表现对比、热门剧目
4. 时段分析：演出时段与票房的关系
5. 营销建议：基于数据的营销策略建议

请以结构化的方式输出分析结果，包含关键数据点和具体建议。"""


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_document(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Document).where(
            and_(
                Document.id == request.document_id,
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
    
    if document.status != DocumentStatus.COMPLETED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文档尚未处理完成"
        )
    
    if not document.extracted_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="文档内容为空"
        )
    
    analyzer = TheaterReportAnalyzer()
    
    custom_prompt = request.custom_prompt or THEATER_ANALYSIS_PROMPT
    analysis_result = await analyzer.analyze(
        document.extracted_text,
        custom_prompt,
        request.analysis_type
    )
    
    document.analysis_result = analysis_result
    await db.commit()
    
    return AnalysisResponse(
        document_id=document.id,
        analysis_type=request.analysis_type,
        summary=analysis_result.get("summary", ""),
        key_insights=analysis_result.get("key_insights", []),
        recommendations=analysis_result.get("recommendations", []),
        data_points=analysis_result.get("data_points"),
        created_at=datetime.utcnow()
    )


@router.get("/{document_id}/result", response_model=AnalysisResponse)
async def get_analysis_result(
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
    
    if not document.analysis_result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析结果不存在，请先进行分析"
        )
    
    analysis = document.analysis_result
    return AnalysisResponse(
        document_id=document.id,
        analysis_type=analysis.get("analysis_type", "general"),
        summary=analysis.get("summary", ""),
        key_insights=analysis.get("key_insights", []),
        recommendations=analysis.get("recommendations", []),
        data_points=analysis.get("data_points"),
        created_at=document.processed_at or datetime.utcnow()
    )


@router.post("/chat", response_model=ChatResponse)
async def chat_with_documents(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    conversation = None
    
    if request.conversation_id:
        result = await db.execute(
            select(Conversation).where(
                and_(
                    Conversation.id == request.conversation_id,
                    Conversation.user_id == current_user.id
                )
            )
        )
        conversation = result.scalar_one_or_none()
    
    if not conversation:
        conversation = Conversation(
            user_id=current_user.id,
            title=request.message[:50] + "..." if len(request.message) > 50 else request.message
        )
        db.add(conversation)
        await db.commit()
        await db.refresh(conversation)
    
    user_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=request.message
    )
    db.add(user_message)
    await db.commit()
    
    context = ""
    if request.document_ids:
        for doc_id in request.document_ids:
            result = await db.execute(
                select(Document).where(
                    and_(
                        Document.id == doc_id,
                        Document.user_id == current_user.id
                    )
                )
            )
            doc = result.scalar_one_or_none()
            if doc and doc.extracted_text:
                context += f"\n\n--- 文档: {doc.original_filename} ---\n{doc.extracted_text[:5000]}"
    
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation.id)
        .order_by(Message.created_at.asc())
        .limit(20)
    )
    history = result.scalars().all()
    
    ai_service = AIService()
    response_content = await ai_service.chat(
        user_message=request.message,
        context=context,
        history=[{"role": m.role.value, "content": m.content} for m in history[:-1]]
    )
    
    assistant_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=response_content
    )
    db.add(assistant_message)
    await db.commit()
    await db.refresh(assistant_message)
    
    return ChatResponse(
        conversation_id=conversation.id,
        message=MessageResponse.model_validate(assistant_message),
        suggested_questions=generate_suggested_questions(response_content)
    )


def generate_suggested_questions(response: str) -> List[str]:
    return [
        "这个数据对市场推广有什么启示？",
        "如何提高观众转化率？",
        "哪些时段的演出最受欢迎？",
        "观众的主要消费特征是什么？"
    ]
