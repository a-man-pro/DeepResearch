import json
from typing import List, Optional, Dict, Any
from openai import AsyncOpenAI

from app.config import settings


class AIService:
    def __init__(self):
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_API_BASE
        )
        self.model = settings.OPENAI_MODEL
    
    async def chat(
        self,
        user_message: str,
        context: str = "",
        history: List[Dict[str, str]] = None,
        system_prompt: str = None
    ) -> str:
        if system_prompt is None:
            system_prompt = """你是一位专业的剧场市场分析助手，专门帮助市场部门分析剧场报表数据。
你的职责是：
1. 分析票房数据，找出收入趋势和机会点
2. 解读观众行为数据，提供观众画像洞察
3. 评估不同演出类型的市场表现
4. 提供数据驱动的营销策略建议
5. 识别潜在的市场风险和机会

请用专业但易懂的语言回答问题，提供具体的数据支持和可执行的建议。"""
        
        messages = [{"role": "system", "content": system_prompt}]
        
        if history:
            messages.extend(history)
        
        if context:
            enhanced_message = f"""参考以下文档内容：
{context}

用户问题：{user_message}"""
        else:
            enhanced_message = user_message
        
        messages.append({"role": "user", "content": enhanced_message})
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=2000
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"AI服务暂时不可用，请稍后重试。错误：{str(e)}"
    
    async def analyze_stream(
        self,
        user_message: str,
        context: str = "",
        history: List[Dict[str, str]] = None
    ):
        system_prompt = """你是一位专业的剧场市场分析助手，专门帮助市场部门分析剧场报表数据。
请用专业但易懂的语言回答问题，提供具体的数据支持和可执行的建议。"""
        
        messages = [{"role": "system", "content": system_prompt}]
        
        if history:
            messages.extend(history)
        
        if context:
            enhanced_message = f"""参考以下文档内容：
{context}

用户问题：{user_message}"""
        else:
            enhanced_message = user_message
        
        messages.append({"role": "user", "content": enhanced_message})
        
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=2000,
                stream=True
            )
            
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    yield chunk.choices[0].delta.content
        except Exception as e:
            yield f"[错误] AI服务暂时不可用：{str(e)}"


class TheaterReportAnalyzer:
    def __init__(self):
        self.ai_service = AIService()
    
    async def analyze(
        self,
        document_content: str,
        prompt_template: str,
        analysis_type: str = "general"
    ) -> Dict[str, Any]:
        prompt = prompt_template.format(document_content=document_content[:10000])
        
        analysis_text = await self.ai_service.chat(
            user_message=prompt,
            system_prompt="你是一位数据分析专家，请按照要求的格式输出分析结果。"
        )
        
        result = self._parse_analysis_result(analysis_text)
        result["analysis_type"] = analysis_type
        result["raw_analysis"] = analysis_text
        
        return result
    
    def _parse_analysis_result(self, text: str) -> Dict[str, Any]:
        result = {
            "summary": "",
            "key_insights": [],
            "recommendations": [],
            "data_points": {}
        }
        
        lines = text.split("\n")
        current_section = None
        current_items = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if "总结" in line or "摘要" in line or "summary" in line.lower():
                if current_section and current_items:
                    result[current_section] = current_items
                current_section = "summary"
                current_items = []
            elif "洞察" in line or "发现" in line or "insight" in line.lower():
                if current_section == "summary":
                    result["summary"] = " ".join(current_items)
                elif current_section and current_items:
                    result[current_section] = current_items
                current_section = "key_insights"
                current_items = []
            elif "建议" in line or "recommendation" in line.lower():
                if current_section and current_items:
                    result[current_section] = current_items
                current_section = "recommendations"
                current_items = []
            elif line.startswith(("-", "•", "*", "1.", "2.", "3.", "4.", "5.")):
                cleaned = line.lstrip("-•*123456789. ").strip()
                if cleaned:
                    current_items.append(cleaned)
            elif current_section:
                current_items.append(line)
        
        if current_section and current_items:
            if current_section == "summary":
                result["summary"] = " ".join(current_items)
            else:
                result[current_section] = current_items
        
        return result
