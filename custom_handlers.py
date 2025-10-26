"""
Example custom task handlers for the Customer Service Agent.
These demonstrate how to extend the agent with new capabilities.
"""

import re
from datetime import datetime
from typing import Dict, List
from customer_service_agent import TaskHandler, CustomerCall, AgentResponse
import uuid


class ComplaintHandler(TaskHandler):
    """Handler for customer complaints and negative feedback."""
    
    def __init__(self):
        self.complaint_keywords = [
            "complaint", "angry", "frustrated", "disappointed", "unhappy",
            "terrible", "awful", "worst", "hate", "disgusted", "furious"
        ]
        self.escalation_required = True
    
    async def can_handle(self, call: CustomerCall) -> bool:
        content_lower = call.content.lower()
        return any(keyword in content_lower for keyword in self.complaint_keywords)
    
    async def process(self, call: CustomerCall) -> AgentResponse:
        response_content = """I sincerely apologize for the negative experience you've had. Your feedback is very important to us, and I want to make sure we address your concerns properly.

I'm immediately escalating your case to our customer care specialist who will contact you within the next 30 minutes to discuss a resolution. 

In the meantime, may I ask for your order number or account details so we can begin investigating this matter right away?"""
        
        return AgentResponse(
            response_id=str(uuid.uuid4()),
            call_id=call.call_id,
            content=response_content,
            confidence=0.9,
            timestamp=datetime.now(),
            response_type="text",
            suggested_actions=["escalate_to_human", "priority_follow_up", "log_complaint"]
        )
    
    @property
    def name(self) -> str:
        return "ComplaintHandler"


class OrderStatusHandler(TaskHandler):
    """Handler for order status inquiries."""
    
    def __init__(self):
        self.status_keywords = ["order", "status", "tracking", "shipped", "delivery", "when will", "where is"]
        # Mock order database
        self.orders = {
            "ORD123": {"status": "shipped", "tracking": "1Z999AA1234567890", "eta": "Tomorrow"},
            "ORD456": {"status": "processing", "tracking": None, "eta": "2-3 business days"},
            "ORD789": {"status": "delivered", "tracking": "1Z999AA0987654321", "eta": "Delivered"},
        }
    
    async def can_handle(self, call: CustomerCall) -> bool:
        content_lower = call.content.lower()
        # Check for status keywords or order number pattern
        has_keywords = any(keyword in content_lower for keyword in self.status_keywords)
        has_order_number = bool(re.search(r'ord\d+|order\s*#?\s*\d+', content_lower))
        return has_keywords or has_order_number
    
    async def process(self, call: CustomerCall) -> AgentResponse:
        # Try to extract order number
        order_match = re.search(r'(ord\d+|\d{3,})', call.content.upper())
        
        if order_match:
            order_num = order_match.group(1)
            if not order_num.startswith('ORD'):
                order_num = f"ORD{order_num}"
            
            if order_num in self.orders:
                order = self.orders[order_num]
                if order["tracking"]:
                    response_content = f"""Great! I found your order {order_num}.

Status: {order['status'].title()}
Tracking Number: {order['tracking']}
Expected Delivery: {order['eta']}

You can track your package directly with the carrier using the tracking number above."""
                else:
                    response_content = f"""I found your order {order_num}.

Status: {order['status'].title()}
Expected Processing Time: {order['eta']}

Your order is being prepared and you'll receive a tracking number once it ships."""
                
                confidence = 0.9
            else:
                response_content = f"I couldn't find an order with number {order_num}. Could you please double-check the order number? It should be in your confirmation email."
                confidence = 0.4
        else:
            response_content = "I'd be happy to help you check your order status. Could you please provide your order number? You can find it in your confirmation email."
            confidence = 0.6
        
        return AgentResponse(
            response_id=str(uuid.uuid4()),
            call_id=call.call_id,
            content=response_content,
            confidence=confidence,
            timestamp=datetime.now(),
            suggested_actions=["provide_tracking"] if confidence > 0.8 else ["request_order_number"]
        )
    
    @property
    def name(self) -> str:
        return "OrderStatusHandler"


class TechnicalSupportHandler(TaskHandler):
    """Handler for technical support inquiries."""
    
    def __init__(self):
        self.tech_keywords = [
            "not working", "broken", "error", "bug", "issue", "problem",
            "can't", "won't", "doesn't work", "troubleshoot", "fix",
            "technical", "support", "help with"
        ]
        self.common_solutions = {
            "login": "Try resetting your password using the 'Forgot Password' link on the login page.",
            "app": "Try closing and reopening the app, or restart your device.",
            "website": "Try clearing your browser cache or using an incognito/private window.",
            "payment": "Verify your payment information is correct and your card hasn't expired.",
            "slow": "This might be a connectivity issue. Try refreshing the page or checking your internet connection."
        }
    
    async def can_handle(self, call: CustomerCall) -> bool:
        content_lower = call.content.lower()
        return any(keyword in content_lower for keyword in self.tech_keywords)
    
    async def process(self, call: CustomerCall) -> AgentResponse:
        content_lower = call.content.lower()
        
        # Find relevant solution
        solution_found = None
        for issue_type, solution in self.common_solutions.items():
            if issue_type in content_lower:
                solution_found = solution
                break
        
        if solution_found:
            response_content = f"""I understand you're experiencing a technical issue. Here's what I recommend trying first:

{solution_found}

If this doesn't resolve the issue, please let me know:
1. What device/browser are you using?
2. What exactly happens when you try?
3. Any error messages you see?

This will help me provide more specific assistance."""
            confidence = 0.7
        else:
            response_content = """I'm here to help with your technical issue. To provide the best assistance, could you please tell me:

1. What specific problem are you experiencing?
2. What device or browser are you using?
3. When did this issue start?
4. Are there any error messages?

With these details, I can provide targeted troubleshooting steps."""
            confidence = 0.5
        
        return AgentResponse(
            response_id=str(uuid.uuid4()),
            call_id=call.call_id,
            content=response_content,
            confidence=confidence,
            timestamp=datetime.now(),
            suggested_actions=["gather_tech_details", "provide_troubleshooting"] if confidence > 0.6 else ["escalate_to_tech"]
        )
    
    @property
    def name(self) -> str:
        return "TechnicalSupportHandler"


class RefundHandler(TaskHandler):
    """Handler for refund and return requests."""
    
    def __init__(self):
        self.refund_keywords = ["refund", "return", "money back", "cancel order", "dispute", "chargeback"]
    
    async def can_handle(self, call: CustomerCall) -> bool:
        content_lower = call.content.lower()
        return any(keyword in content_lower for keyword in self.refund_keywords)
    
    async def process(self, call: CustomerCall) -> AgentResponse:
        response_content = """I'd be happy to help you with your refund request. Our return policy allows returns within 30 days of purchase.

To process your refund, I'll need:
1. Your order number
2. Reason for return (optional but helps us improve)
3. Confirmation that items are in original condition

Returns process:
• Digital items: Immediate refund upon approval
• Physical items: Refund processed once we receive the item
• Refunds typically appear in 3-5 business days

Would you like me to start the return process for you?"""
        
        return AgentResponse(
            response_id=str(uuid.uuid4()),
            call_id=call.call_id,
            content=response_content,
            confidence=0.8,
            timestamp=datetime.now(),
            suggested_actions=["initiate_return", "collect_order_info", "verify_policy"]
        )
    
    @property
    def name(self) -> str:
        return "RefundHandler"


# Example of how to add these handlers to the agent
async def demo_custom_handlers():
    """Demonstrate custom task handlers."""
    from customer_service_agent import CustomerServiceAgent
    
    # Create agent and add custom handlers
    agent = CustomerServiceAgent()
    agent.add_task_handler(ComplaintHandler())
    agent.add_task_handler(OrderStatusHandler())
    agent.add_task_handler(TechnicalSupportHandler())
    agent.add_task_handler(RefundHandler())
    
    print("🤖 Customer Service Agent with Custom Handlers")
    print("=" * 50)
    
    # Test custom handlers
    test_cases = [
        ("I'm really angry about my terrible experience!", "customer_001"),
        ("Where is my order ORD123?", "customer_002"),
        ("The app won't work on my phone", "customer_003"),
        ("I want a refund for my recent purchase", "customer_004"),
        ("I have a complaint about your service", "customer_005"),
    ]
    
    for content, customer_id in test_cases:
        print(f"\n📞 Customer {customer_id}: {content}")
        response = await agent.process_call(content, customer_id)
        print(f"🤖 Agent Response:")
        print(f"   {response.content[:100]}..." if len(response.content) > 100 else f"   {response.content}")
        print(f"   Confidence: {response.confidence:.2f}")
        if response.suggested_actions:
            print(f"   Actions: {', '.join(response.suggested_actions)}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(demo_custom_handlers())
