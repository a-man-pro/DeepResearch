from typing import Dict, List, Optional, Any, Callable
from abc import ABC, abstractmethod
from datetime import datetime
import time


class BaseAgent(ABC):
    def __init__(self, name: str):
        self.name = name
        self._middleware: List[Callable] = []
    
    def add_middleware(self, middleware: Callable):
        self._middleware.append(middleware)
    
    async def process(self, context: 'AgentContext', input_data: Any) -> Any:
        for mw in self._middleware:
            input_data = await mw.before_process(self, input_data)
        
        result = await self._process(context, input_data)
        
        for mw in self._middleware:
            result = await mw.after_process(self, result)
        
        return result
    
    @abstractmethod
    async def _process(self, context: 'AgentContext', input_data: Any) -> Any:
        pass


class AgentMiddleware(ABC):
    async def before_process(self, agent: BaseAgent, input_data: Any) -> Any:
        return input_data
    
    async def after_process(self, agent: BaseAgent, result: Any) -> Any:
        return result
