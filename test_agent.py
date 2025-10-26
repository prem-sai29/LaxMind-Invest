"""
Test suite for the Customer Service Agent
"""

import pytest
import asyncio
from datetime import datetime
from customer_service_agent import (
    CustomerServiceAgent, CustomerCall, AgentResponse, 
    QuestionAnsweringHandler, TaskHandler
)
import uuid


class MockHandler(TaskHandler):
    """Mock handler for testing."""
    
    def __init__(self, can_handle_result=True, response_content="Mock response"):
        self.can_handle_result = can_handle_result
        self.response_content = response_content
    
    async def can_handle(self, call: CustomerCall) -> bool:
        return self.can_handle_result
    
    async def process(self, call: CustomerCall) -> AgentResponse:
        return AgentResponse(
            response_id=str(uuid.uuid4()),
            call_id=call.call_id,
            content=self.response_content,
            confidence=0.8,
            timestamp=datetime.now()
        )
    
    @property
    def name(self) -> str:
        return "MockHandler"


class TestCustomerCall:
    """Test CustomerCall data class."""
    
    def test_customer_call_creation(self):
        call = CustomerCall(
            call_id="test_123",
            customer_id="cust_456",
            timestamp=datetime.now(),
            content="Test content"
        )
        assert call.call_id == "test_123"
        assert call.customer_id == "cust_456"
        assert call.content == "Test content"
        assert call.call_type == "voice"
        assert call.priority == "normal"
        assert call.status == "pending"
        assert call.metadata == {}


class TestQuestionAnsweringHandler:
    """Test the built-in question answering handler."""
    
    @pytest.fixture
    def handler(self):
        return QuestionAnsweringHandler()
    
    @pytest.mark.asyncio
    async def test_can_handle_questions(self, handler):
        question_call = CustomerCall(
            call_id="test_1",
            customer_id="cust_1",
            timestamp=datetime.now(),
            content="What are your business hours?"
        )
        assert await handler.can_handle(question_call) == True
        
        statement_call = CustomerCall(
            call_id="test_2",
            customer_id="cust_2",
            timestamp=datetime.now(),
            content="I love your service"
        )
        assert await handler.can_handle(statement_call) == False
    
    @pytest.mark.asyncio
    async def test_process_known_question(self, handler):
        call = CustomerCall(
            call_id="test_1",
            customer_id="cust_1",
            timestamp=datetime.now(),
            content="What are your business hours?"
        )
        response = await handler.process(call)
        assert "business hours" in response.content.lower()
        assert response.confidence > 0.5
        assert response.call_id == call.call_id
    
    @pytest.mark.asyncio
    async def test_process_unknown_question(self, handler):
        call = CustomerCall(
            call_id="test_1",
            customer_id="cust_1",
            timestamp=datetime.now(),
            content="What is the meaning of life?"
        )
        response = await handler.process(call)
        assert "human agent" in response.content.lower()
        assert response.confidence < 0.5
        assert "escalate_to_human" in response.suggested_actions


class TestCustomerServiceAgent:
    """Test the main CustomerServiceAgent class."""
    
    @pytest.fixture
    def agent(self):
        return CustomerServiceAgent()
    
    def test_agent_initialization(self, agent):
        assert agent.router is not None
        assert len(agent.call_history) == 0
        assert len(agent.response_history) == 0
        assert len(agent.router.handlers) >= 1  # At least the default QA handler
    
    def test_add_task_handler(self, agent):
        initial_count = len(agent.router.handlers)
        mock_handler = MockHandler()
        agent.add_task_handler(mock_handler)
        assert len(agent.router.handlers) == initial_count + 1
    
    @pytest.mark.asyncio
    async def test_process_call_basic(self, agent):
        response = await agent.process_call("What are your hours?", "customer_1")
        
        assert isinstance(response, AgentResponse)
        assert response.content is not None
        assert len(agent.call_history) == 1
        assert len(agent.response_history) == 1
        assert agent.call_history[0].customer_id == "customer_1"
    
    @pytest.mark.asyncio
    async def test_process_call_with_custom_handler(self, agent):
        # Add a mock handler that always handles calls
        mock_handler = MockHandler(can_handle_result=True, response_content="Custom response")
        agent.add_task_handler(mock_handler)
        
        response = await agent.process_call("Any content", "customer_1")
        assert "Custom response" in response.content
    
    @pytest.mark.asyncio
    async def test_process_call_no_handler(self, agent):
        # Remove all handlers to test fallback
        agent.router.handlers = []
        
        response = await agent.process_call("Unknown request", "customer_1")
        assert "human agent" in response.content.lower()
        assert "escalate_to_human" in response.suggested_actions
    
    def test_get_call_history(self, agent):
        # Add some mock calls
        call1 = CustomerCall("id1", "cust1", datetime.now(), "content1")
        call2 = CustomerCall("id2", "cust2", datetime.now(), "content2")
        call3 = CustomerCall("id3", "cust1", datetime.now(), "content3")
        
        agent.call_history.extend([call1, call2, call3])
        
        # Test getting all history
        all_history = agent.get_call_history()
        assert len(all_history) == 3
        
        # Test getting history for specific customer
        cust1_history = agent.get_call_history("cust1")
        assert len(cust1_history) == 2
        assert all(call.customer_id == "cust1" for call in cust1_history)
    
    def test_get_statistics_empty(self, agent):
        stats = agent.get_statistics()
        assert stats["total_calls"] == 0
    
    def test_get_statistics_with_data(self, agent):
        # Add mock calls with different statuses
        calls = [
            CustomerCall("id1", "cust1", datetime.now(), "content1", status="completed"),
            CustomerCall("id2", "cust2", datetime.now(), "content2", status="completed"),
            CustomerCall("id3", "cust3", datetime.now(), "content3", status="failed"),
        ]
        agent.call_history.extend(calls)
        
        # Add mock responses
        responses = [
            AgentResponse("rid1", "id1", "response1", 0.8, datetime.now()),
            AgentResponse("rid2", "id2", "response2", 0.6, datetime.now()),
            AgentResponse("rid3", "id3", "response3", 0.4, datetime.now()),
        ]
        agent.response_history.extend(responses)
        
        stats = agent.get_statistics()
        assert stats["total_calls"] == 3
        assert stats["completed_calls"] == 2
        assert stats["failed_calls"] == 1
        assert stats["success_rate"] == 2/3
        assert stats["average_confidence"] == (0.8 + 0.6 + 0.4) / 3
    
    def test_export_data(self, agent):
        # Add some test data
        call = CustomerCall("id1", "cust1", datetime.now(), "content1")
        response = AgentResponse("rid1", "id1", "response1", 0.8, datetime.now())
        
        agent.call_history.append(call)
        agent.response_history.append(response)
        
        exported_data = agent.export_data()
        assert "calls" in exported_data
        assert "responses" in exported_data
        assert "statistics" in exported_data
        assert len(exported_data["calls"]) == 1
        assert len(exported_data["responses"]) == 1


# Integration tests
class TestIntegration:
    """Test complete workflows."""
    
    @pytest.mark.asyncio
    async def test_full_conversation_workflow(self):
        agent = CustomerServiceAgent()
        
        # Simulate a multi-turn conversation
        calls = [
            ("What are your business hours?", "customer_1"),
            ("How do I return an item?", "customer_1"),
            ("I have a complaint", "customer_2"),
        ]
        
        responses = []
        for content, customer_id in calls:
            response = await agent.process_call(content, customer_id)
            responses.append(response)
        
        # Verify all calls were processed
        assert len(responses) == 3
        assert all(isinstance(r, AgentResponse) for r in responses)
        assert len(agent.call_history) == 3
        assert len(agent.response_history) == 3
        
        # Verify customer history
        customer_1_history = agent.get_call_history("customer_1")
        assert len(customer_1_history) == 2
        
        customer_2_history = agent.get_call_history("customer_2")
        assert len(customer_2_history) == 1


# Performance tests
class TestPerformance:
    """Test performance characteristics."""
    
    @pytest.mark.asyncio
    async def test_concurrent_calls(self):
        agent = CustomerServiceAgent()
        
        # Create multiple concurrent calls
        async def process_call_wrapper(i):
            return await agent.process_call(f"Question {i}", f"customer_{i}")
        
        # Process 10 calls concurrently
        tasks = [process_call_wrapper(i) for i in range(10)]
        responses = await asyncio.gather(*tasks)
        
        # Verify all calls were processed
        assert len(responses) == 10
        assert len(agent.call_history) == 10
        assert len(agent.response_history) == 10
        
        # Verify each response is valid
        for i, response in enumerate(responses):
            assert isinstance(response, AgentResponse)
            assert response.content is not None


if __name__ == "__main__":
    # Run basic tests without pytest
    import sys
    
    async def run_basic_tests():
        print("Running basic tests...")
        
        # Test agent creation
        agent = CustomerServiceAgent()
        print("✓ Agent created successfully")
        
        # Test call processing
        response = await agent.process_call("What are your hours?", "test_customer")
        assert response.content is not None
        print("✓ Call processed successfully")
        
        # Test custom handler
        mock_handler = MockHandler()
        agent.add_task_handler(mock_handler)
        print("✓ Custom handler added successfully")
        
        # Test statistics
        stats = agent.get_statistics()
        assert stats["total_calls"] > 0
        print("✓ Statistics retrieved successfully")
        
        print("\nAll basic tests passed! ✅")
        print(f"Processed {stats['total_calls']} calls with {stats['success_rate']:.1%} success rate")
    
    asyncio.run(run_basic_tests())
