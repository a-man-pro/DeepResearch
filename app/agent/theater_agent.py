from typing import List, Dict, Optional, Any
from app.agent.base import BaseAgent
from app.agent.observability import AgentTracer, AgentContext, uuid4_short
from app.agent.metrics import MetricsCollector, Timer
from app.agent.audit import AuditLogger, AuditEventType
from app.config import settings
import time


class TheaterAnalysisAgent(BaseAgent):
    def __init__(self):
        super().__init__("TheaterAnalysisAgent")
        self.tracer = AgentTracer.get_instance()
        self.metrics = MetricsCollector.get_instance()
        self.audit = AuditLogger.get_instance()
    
    async def analyze(
        self,
        user_id: str,
        conversation_id: str,
        document_content: str,
        analysis_prompt: str,
        context_messages: List[Dict] = None,
        trace_id: str = None
    ) -> Dict[str, Any]:
        trace_id = trace_id or uuid4_short()
        
        ctx = self.tracer.create_context(trace_id)
        
        timer = Timer()
        
        self.audit.log_agent_start(
            user_id=user_id,
            conversation_id=conversation_id,
            request_data={
                "analysis_prompt": analysis_prompt,
                "document_length": len(document_content),
                "context_messages": len(context_messages) if context_messages else 0
            },
            trace_id=trace_id
        )
        
        analysis_span = self.tracer.start_span("analysis.full", trace_id=trace_id, context=ctx)
        analysis_span.add_attribute("user_id", user_id)
        analysis_span.add_attribute("conversation_id", conversation_id)
        analysis_span.add_attribute("document_length", len(document_content))
        
        try:
            processed_content = await self._process_document(document_content, ctx, trace_id)
            
            context_data = await self._build_context(context_messages, ctx, trace_id)
            
            prompt = self._build_prompt(processed_content, analysis_prompt, context_data)
            
            response_data = await self._call_llm(
                prompt=prompt,
                user_id=user_id,
                conversation_id=conversation_id,
                ctx=ctx,
                trace_id=trace_id
            )
            
            result = {
                "content": response_data["content"],
                "model": response_data["model"],
                "usage": response_data["usage"],
                "trace_id": trace_id,
                "spans": ctx.get_spans()
            }
            
            analysis_span.add_attribute("result_length", len(response_data["content"]))
            self.tracer.end_span(analysis_span, "success")
            
            self.audit.log_agent_end(
                user_id=user_id,
                conversation_id=conversation_id,
                result_summary={
                    "content_length": len(response_data["content"]),
                    "model": response_data["model"],
                    "latency_ms": timer.elapsed_ms()
                },
                trace_id=trace_id
            )
            
            self.metrics.record_analysis(
                analysis_type="theater_report",
                success=True
            )
            
            self.tracer.remove_context(trace_id)
            
            return result
            
        except Exception as e:
            self.tracer.end_span(analysis_span, "error", str(e))
            
            self.audit.log_event(
                event_type=AuditEventType.ANALYSIS_ERROR,
                user_id=user_id,
                conversation_id=conversation_id,
                trace_id=trace_id,
                data={"error": str(e)}
            )
            
            self.metrics.record_analysis(
                analysis_type="theater_report",
                success=False
            )
            
            self.tracer.remove_context(trace_id)
            raise
    
    async def _process_document(self, content: str, ctx: AgentContext, trace_id: str) -> str:
        span = self.tracer.start_span("document.clean", trace_id=trace_id, context=ctx)
        timer = Timer()
        
        try:
            cleaned = content.strip()
            
            self.tracer.record_document_processing(
                trace_id=trace_id,
                document_id="inline",
                document_type="text",
                processing_time_ms=timer.elapsed_ms(),
                extracted_content_length=len(cleaned),
                success=True,
                context=ctx
            )
            
            self.tracer.end_span(span, "success")
            return cleaned
            
        except Exception as e:
            self.tracer.end_span(span, "error", str(e))
            raise
    
    async def _build_context(self, messages: List[Dict], ctx: AgentContext, 
                            trace_id: str) -> str:
        if not messages:
            return ""
        
        span = self.tracer.start_span("context.build", trace_id=trace_id, context=ctx)
        
        context_str = ""
        for msg in messages[-5:]:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            context_str += f"\n{role.upper()}: {content}"
        
        span.add_attribute("context_length", len(context_str))
        span.add_attribute("messages_count", len(messages))
        self.tracer.end_span(span, "success")
        
        return context_str
    
    def _build_prompt(self, document_content: str, analysis_prompt: str, 
                     context: str = "") -> str:
        prompt = f"""你是一个专业的剧场企业报表分析助手。请分析以下报表内容，并回答用户的问题。

## 报表内容：
{document_content}

## 历史上下文：
{context if context else "（无历史对话）"}

## 用户问题：
{analysis_prompt}

请提供专业、准确的分析结果。"""
        
        return prompt
    
    async def _call_llm(
        self,
        prompt: str,
        user_id: str,
        conversation_id: str,
        ctx: AgentContext,
        trace_id: str
    ) -> Dict[str, Any]:
        llm_span = self.tracer.start_span("llm.call", trace_id=trace_id, context=ctx)
        timer = Timer()
        
        model = getattr(settings, 'OPENAI_MODEL', 'gpt-3.5-turbo')
        api_key = getattr(settings, 'OPENAI_API_KEY', None)
        
        try:
            if not api_key:
                raise ValueError("OpenAI API key not configured")
            
            import openai
            openai.api_key = api_key
            
            response = await openai.ChatCompletion.acreate(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=2000
            )
            
            latency = timer.elapsed()
            usage = response.usage
            
            self.tracer.record_llm_call(
                trace_id=trace_id,
                model=model,
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                latency_ms=latency * 1000,
                response_id=response.id,
                user_message=prompt,
                assistant_response=response.choices[0].message.content,
                context=ctx
            )
            
            self.metrics.record_llm_call(
                model=model,
                latency=latency,
                tokens={
                    "prompt": usage.prompt_tokens,
                    "completion": usage.completion_tokens,
                    "total": usage.total_tokens
                },
                success=True
            )
            
            self.audit.log_llm_call(
                user_id=user_id,
                conversation_id=conversation_id,
                model=model,
                latency_ms=latency * 1000,
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                trace_id=trace_id,
                span_id=llm_span.span_id,
                success=True
            )
            
            self.tracer.end_span(llm_span, "success")
            
            return {
                "content": response.choices[0].message.content,
                "model": model,
                "usage": {
                    "prompt_tokens": usage.prompt_tokens,
                    "completion_tokens": usage.completion_tokens,
                    "total_tokens": usage.total_tokens
                },
                "response_id": response.id
            }
            
        except Exception as e:
            latency = timer.elapsed()
            
            self.tracer.record_llm_error(
                trace_id=trace_id,
                model=model,
                error=str(e),
                latency_ms=latency * 1000,
                context=ctx
            )
            
            self.metrics.record_llm_call(
                model=model,
                latency=latency,
                tokens={"prompt": 0, "completion": 0},
                success=False
            )
            
            self.audit.log_llm_call(
                user_id=user_id,
                conversation_id=conversation_id,
                model=model,
                latency_ms=latency * 1000,
                prompt_tokens=0,
                completion_tokens=0,
                trace_id=trace_id,
                span_id=llm_span.span_id,
                success=False,
                error=str(e)
            )
            
            self.tracer.end_span(llm_span, "error", str(e))
            raise
    
    async def _process(self, context: AgentContext, input_data: Any) -> Any:
        return await self.analyze(
            user_id=input_data["user_id"],
            conversation_id=input_data["conversation_id"],
            document_content=input_data["document_content"],
            analysis_prompt=input_data["analysis_prompt"],
            context_messages=input_data.get("context_messages"),
            trace_id=input_data.get("trace_id")
        )


agent_instance: Optional[TheaterAnalysisAgent] = None


def get_theater_agent() -> TheaterAnalysisAgent:
    global agent_instance
    if agent_instance is None:
        agent_instance = TheaterAnalysisAgent()
    return agent_instance
