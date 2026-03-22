import json
from typing import Optional
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from datetime import datetime

from app.database import AsyncSessionLocal
from app.models.models import User, Conversation, Message, MessageRole, Document
from app.services.ai_service import AIService
from app.core.security import decode_token

router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict = {}
    
    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active_connections:
            self.active_connections[user_id] = []
        self.active_connections[user_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active_connections:
            if websocket in self.active_connections[user_id]:
                self.active_connections[user_id].remove(websocket)
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
    
    async def send_message(self, message: str, user_id: str):
        if user_id in self.active_connections:
            for connection in self.active_connections[user_id]:
                await connection.send_text(message)


manager = ConnectionManager()


@router.websocket("/chat/{token}")
async def websocket_chat(
    websocket: WebSocket,
    token: str
):
    payload = decode_token(token)
    if not payload:
        await websocket.close(code=4001, reason="Invalid token")
        return
    
    user_id = payload.get("sub")
    if not user_id:
        await websocket.close(code=4001, reason="Invalid token payload")
        return
    
    await manager.connect(websocket, user_id)
    
    try:
        while True:
            data = await websocket.receive_text()
            message_data = json.loads(data)
            
            async with AsyncSessionLocal() as db:
                conversation_id = message_data.get("conversation_id")
                user_message = message_data.get("message", "")
                document_ids = message_data.get("document_ids", [])
                
                conversation = None
                if conversation_id:
                    result = await db.execute(
                        select(Conversation).where(
                            and_(
                                Conversation.id == conversation_id,
                                Conversation.user_id == user_id
                            )
                        )
                    )
                    conversation = result.scalar_one_or_none()
                
                if not conversation:
                    conversation = Conversation(
                        user_id=user_id,
                        title=user_message[:50] + "..." if len(user_message) > 50 else user_message
                    )
                    db.add(conversation)
                    await db.commit()
                    await db.refresh(conversation)
                
                user_msg = Message(
                    conversation_id=conversation.id,
                    role=MessageRole.USER,
                    content=user_message
                )
                db.add(user_msg)
                await db.commit()
                
                await websocket.send_text(json.dumps({
                    "type": "conversation_created",
                    "conversation_id": conversation.id
                }))
                
                context = ""
                for doc_id in document_ids:
                    result = await db.execute(
                        select(Document).where(Document.id == doc_id)
                    )
                    doc = result.scalar_one_or_none()
                    if doc and doc.extracted_text:
                        context += f"\n\n--- 文档: {doc.original_filename} ---\n{doc.extracted_text[:5000]}"
                
                ai_service = AIService()
                
                assistant_content = ""
                async for chunk in ai_service.analyze_stream(
                    user_message=user_message,
                    context=context
                ):
                    assistant_content += chunk
                    await websocket.send_text(json.dumps({
                        "type": "chunk",
                        "content": chunk
                    }))
                
                assistant_msg = Message(
                    conversation_id=conversation.id,
                    role=MessageRole.ASSISTANT,
                    content=assistant_content
                )
                db.add(assistant_msg)
                await db.commit()
                
                await websocket.send_text(json.dumps({
                    "type": "done",
                    "message_id": assistant_msg.id
                }))
    
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id)
    except Exception as e:
        await websocket.send_text(json.dumps({
            "type": "error",
            "message": str(e)
        }))
        manager.disconnect(websocket, user_id)
