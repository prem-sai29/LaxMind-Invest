"""
Customer Service Agent
A modular agent system for handling customer calls and answering questions
with extensible task management capabilities.
"""

import json
import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from abc import ABC, abstractmethod
import uuid


@dataclass
class CustomerCall:
    """Represents a customer call with metadata and content."""
    call_id: str
    customer_id: str
    timestamp: datetime
    content: str
    call_type: str = "voice"  # voice, chat, email
    priority: str = "normal"  # low, normal, high, urgent
    status: str = "pending"  # pending, processing, completed, failed
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class AgentResponse:
    """Represents an agent's response to a customer inquiry."""
    response_id: str
    call_id: str
    content: str
    confidence: float
    timestamp: datetime
    response_type: str = "text"  # text, audio, action
    suggested_actions: List[str] = None
    
    def __post_init__(self):
        if self.suggested_actions is None:
            self.suggested_actions = []


class TaskHandler(ABC):
    """Abstract base class for task handlers."""
    
    @abstractmethod
    async def can_handle(self, call: CustomerCall) -> bool:
        """Check if this handler can process the given call."""
        pass
    
    @abstractmethod
    async def process(self, call: CustomerCall) -> AgentResponse:
        """Process the call and return a response."""
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of this task handler."""
        pass


class QuestionAnsweringHandler(TaskHandler):
    """Handler for general question answering."""
    
    def __init__(self, knowledge_base: Dict[str, str] = None):
        self.knowledge_base = knowledge_base or {}
        self._setup_default_knowledge()
    
    def _setup_default_knowledge(self):
        """Set up default knowledge base entries."""
        default_kb = {
            "hours": "Our business hours are Monday-Friday 9AM-5PM EST.",
            "contact": "You can reach us at support@company.com or call 1-800-SUPPORT.",
            "shipping": "Standard shipping takes 3-5 business days. Express shipping is available.",
            "returns": "You can return items within 30 days of purchase for a full refund.",
            "payment": "We accept all major credit cards, PayPal, and bank transfers.",
        }
        self.knowledge_base.update(default_kb)
    
    async def can_handle(self, call: CustomerCall) -> bool:
        """Check if this is a question that can be answered from knowledge base."""
        # Simple keyword matching for demo - could be enhanced with NLP
        content_lower = call.content.lower()
        question_indicators = ["?", "how", "what", "when", "where", "why", "can i", "do you"]
        return any(indicator in content_lower for indicator in question_indicators)
    
    async def process(self, call: CustomerCall) -> AgentResponse:
        """Process the question and provide an answer."""
        content_lower = call.content.lower()
        
        # Find relevant knowledge base entries
        relevant_answers = []
        for key, answer in self.knowledge_base.items():
            if key in content_lower:
                relevant_answers.append(answer)
        
        if relevant_answers:
            response_content = "\n\n".join(relevant_answers)
            confidence = 0.8
        else:
            response_content = "I understand your question, but I don't have specific information about that topic. Let me connect you with a human agent who can better assist you."
            confidence = 0.3
        
        return AgentResponse(
            response_id=str(uuid.uuid4()),
            call_id=call.call_id,
            content=response_content,
            confidence=confidence,
            timestamp=datetime.now(),
            suggested_actions=["escalate_to_human"] if confidence < 0.5 else []
        )
    
    @property
    def name(self) -> str:
        return "QuestionAnswering"


class CallRouter:
    """Routes calls to appropriate handlers based on content analysis."""
    
    def __init__(self):
        self.handlers: List[TaskHandler] = []
    
    def add_handler(self, handler: TaskHandler):
        """Add a task handler to the router."""
        self.handlers.append(handler)
    
    async def route_call(self, call: CustomerCall) -> Optional[TaskHandler]:
        """Find the best handler for the given call."""
        for handler in self.handlers:
            if await handler.can_handle(call):
                return handler
        return None


class CustomerServiceAgent:
    """Main customer service agent that coordinates call handling."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.router = CallRouter()
        self.call_history: List[CustomerCall] = []
        self.response_history: List[AgentResponse] = []
        self._setup_logging()
        self._setup_default_handlers()
    
    def _setup_logging(self):
        """Set up logging for the agent."""
        log_level = self.config.get("log_level", "INFO")
        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def _setup_default_handlers(self):
        """Set up default task handlers."""
        # Add question answering handler
        qa_handler = QuestionAnsweringHandler()
        self.router.add_handler(qa_handler)
    
    def add_task_handler(self, handler: TaskHandler):
        """Add a custom task handler to the agent."""
        self.router.add_handler(handler)
        self.logger.info(f"Added task handler: {handler.name}")
    
    async def process_call(self, call_content: str, customer_id: str = None, 
                          call_type: str = "voice", priority: str = "normal") -> AgentResponse:
        """Process an incoming customer call."""
        # Create call object
        call = CustomerCall(
            call_id=str(uuid.uuid4()),
            customer_id=customer_id or f"customer_{uuid.uuid4().hex[:8]}",
            timestamp=datetime.now(),
            content=call_content,
            call_type=call_type,
            priority=priority
        )
        
        self.logger.info(f"Processing call {call.call_id} from customer {call.customer_id}")
        self.call_history.append(call)
        
        try:
            # Route call to appropriate handler
            handler = await self.router.route_call(call)
            
            if handler:
                call.status = "processing"
                response = await handler.process(call)
                call.status = "completed"
                
                self.logger.info(f"Call {call.call_id} handled by {handler.name}")
            else:
                # No handler found - create default response
                response = AgentResponse(
                    response_id=str(uuid.uuid4()),
                    call_id=call.call_id,
                    content="I apologize, but I'm not sure how to help with that specific request. Let me connect you with a human agent.",
                    confidence=0.1,
                    timestamp=datetime.now(),
                    suggested_actions=["escalate_to_human"]
                )
                call.status = "completed"
                self.logger.warning(f"No handler found for call {call.call_id}")
            
            self.response_history.append(response)
            return response
            
        except Exception as e:
            call.status = "failed"
            self.logger.error(f"Error processing call {call.call_id}: {str(e)}")
            
            error_response = AgentResponse(
                response_id=str(uuid.uuid4()),
                call_id=call.call_id,
                content="I'm experiencing technical difficulties. Please try again or contact our support team directly.",
                confidence=0.0,
                timestamp=datetime.now(),
                suggested_actions=["escalate_to_human", "retry_later"]
            )
            self.response_history.append(error_response)
            return error_response
    
    def get_call_history(self, customer_id: str = None) -> List[CustomerCall]:
        """Get call history, optionally filtered by customer."""
        if customer_id:
            return [call for call in self.call_history if call.customer_id == customer_id]
        return self.call_history.copy()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get agent performance statistics."""
        total_calls = len(self.call_history)
        if total_calls == 0:
            return {"total_calls": 0}
        
        completed_calls = len([c for c in self.call_history if c.status == "completed"])
        failed_calls = len([c for c in self.call_history if c.status == "failed"])
        
        avg_confidence = sum(r.confidence for r in self.response_history) / len(self.response_history) if self.response_history else 0
        
        return {
            "total_calls": total_calls,
            "completed_calls": completed_calls,
            "failed_calls": failed_calls,
            "success_rate": completed_calls / total_calls if total_calls > 0 else 0,
            "average_confidence": avg_confidence,
            "active_handlers": len(self.router.handlers)
        }
    
    def export_data(self) -> Dict[str, Any]:
        """Export call and response data for analysis."""
        return {
            "calls": [asdict(call) for call in self.call_history],
            "responses": [asdict(response) for response in self.response_history],
            "statistics": self.get_statistics()
        }


# Example usage and testing
async def demo_agent():
    """Demonstrate the customer service agent."""
    agent = CustomerServiceAgent()
    
    print("🤖 Customer Service Agent Demo")
    print("=" * 40)
    
    # Test various types of customer inquiries
    test_calls = [
        ("What are your business hours?", "customer_001"),
        ("How can I return an item?", "customer_002"),
        ("Can you help me with my account?", "customer_001"),
        ("I need to know about shipping options", "customer_003"),
        ("This is just a random statement", "customer_004"),
    ]
    
    for content, customer_id in test_calls:
        print(f"\n📞 Customer {customer_id}: {content}")
        response = await agent.process_call(content, customer_id)
        print(f"🤖 Agent: {response.content}")
        print(f"   Confidence: {response.confidence:.2f}")
        if response.suggested_actions:
            print(f"   Suggested Actions: {', '.join(response.suggested_actions)}")
    
    # Show statistics
    print(f"\n📊 Agent Statistics:")
    stats = agent.get_statistics()
    for key, value in stats.items():
        print(f"   {key}: {value}")


if __name__ == "__main__":
    asyncio.run(demo_agent())
