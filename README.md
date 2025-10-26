# Customer Service Agent

A modular and extensible customer service agent that can handle customer calls, answer questions, and route inquiries to appropriate handlers.

## Features

- **Modular Architecture**: Easily extensible with custom task handlers
- **Call Management**: Process various types of customer communications (voice, chat, email)
- **Question Answering**: Built-in knowledge base for common questions
- **Smart Routing**: Automatically route calls to appropriate handlers
- **Configurable**: JSON-based configuration for easy customization
- **Logging & Analytics**: Track performance and call statistics
- **Extensible Tasks**: Add new capabilities through custom handlers

## Quick Start

### Basic Usage

```python
import asyncio
from customer_service_agent import CustomerServiceAgent

async def main():
    # Create agent
    agent = CustomerServiceAgent()
    
    # Process a customer call
    response = await agent.process_call(
        "What are your business hours?",
        customer_id="customer_001"
    )
    
    print(f"Agent: {response.content}")
    print(f"Confidence: {response.confidence}")

asyncio.run(main())
```

### With Custom Handlers

```python
from custom_handlers import ComplaintHandler, OrderStatusHandler

# Create agent and add custom handlers
agent = CustomerServiceAgent()
agent.add_task_handler(ComplaintHandler())
agent.add_task_handler(OrderStatusHandler())

# The agent will now handle complaints and order status inquiries
```

## Architecture

### Core Components

1. **CustomerServiceAgent**: Main orchestrator
2. **CallRouter**: Routes calls to appropriate handlers
3. **TaskHandler**: Abstract base class for custom handlers
4. **CustomerCall**: Represents incoming customer communications
5. **AgentResponse**: Structured response from the agent

### Built-in Handlers

- **QuestionAnsweringHandler**: Handles general questions using knowledge base

### Custom Handler Examples

The project includes several example custom handlers:

- **ComplaintHandler**: Manages customer complaints with priority escalation
- **OrderStatusHandler**: Provides order tracking and status updates
- **TechnicalSupportHandler**: Offers technical troubleshooting assistance
- **RefundHandler**: Processes refund and return requests

## Configuration

Configure the agent using `config.json`:

```json
{
  "agent_config": {
    "name": "CustomerServiceAgent",
    "log_level": "INFO",
    "max_call_history": 1000,
    "default_confidence_threshold": 0.5
  },
  "knowledge_base": {
    "hours": "Business hours information...",
    "shipping": "Shipping policy details..."
  },
  "escalation_rules": {
    "low_confidence_threshold": 0.3,
    "priority_keywords": ["urgent", "emergency"]
  }
}
```

## Creating Custom Handlers

To create a custom task handler, inherit from `TaskHandler`:

```python
from customer_service_agent import TaskHandler, CustomerCall, AgentResponse

class MyCustomHandler(TaskHandler):
    async def can_handle(self, call: CustomerCall) -> bool:
        # Return True if this handler can process the call
        return "my_keyword" in call.content.lower()
    
    async def process(self, call: CustomerCall) -> AgentResponse:
        # Process the call and return a response
        return AgentResponse(
            response_id=str(uuid.uuid4()),
            call_id=call.call_id,
            content="My custom response",
            confidence=0.8,
            timestamp=datetime.now()
        )
    
    @property
    def name(self) -> str:
        return "MyCustomHandler"

# Add to agent
agent.add_task_handler(MyCustomHandler())
```

## Data Models

### CustomerCall
- `call_id`: Unique identifier
- `customer_id`: Customer identifier
- `content`: Call content/transcript
- `call_type`: voice, chat, email
- `priority`: low, normal, high, urgent
- `status`: pending, processing, completed, failed
- `metadata`: Additional data

### AgentResponse
- `response_id`: Unique identifier
- `call_id`: Associated call ID
- `content`: Response content
- `confidence`: Confidence score (0.0-1.0)
- `response_type`: text, audio, action
- `suggested_actions`: List of recommended actions

## API Reference

### CustomerServiceAgent Methods

- `process_call(content, customer_id, call_type, priority)`: Process a customer call
- `add_task_handler(handler)`: Add a custom task handler
- `get_call_history(customer_id)`: Retrieve call history
- `get_statistics()`: Get performance statistics
- `export_data()`: Export data for analysis

## Testing

Run the demo to see the agent in action:

```bash
python customer_service_agent.py
```

Test with custom handlers:

```bash
python custom_handlers.py
```

## Use Cases

- **Customer Support**: Handle common customer inquiries
- **Order Management**: Track orders and shipments
- **Technical Support**: Provide troubleshooting assistance
- **Complaint Resolution**: Manage negative feedback with proper escalation
- **FAQ Automation**: Answer frequently asked questions
- **Multi-channel Support**: Handle voice, chat, and email communications

## Extensibility

The agent is designed to be easily extended:

1. **Add New Handlers**: Create handlers for specific domains
2. **Enhance Knowledge Base**: Expand the question-answering capabilities
3. **Custom Routing**: Implement sophisticated call routing logic
4. **Integration**: Connect with external systems (CRM, ticketing, etc.)
5. **Analytics**: Add custom metrics and reporting

## Future Enhancements

- Integration with speech-to-text for voice calls
- Natural language understanding improvements
- Multi-language support
- Integration with external APIs (CRM, inventory systems)
- Machine learning-based response optimization
- Real-time dashboard for monitoring

## Contributing

To add new task handlers or extend functionality:

1. Follow the `TaskHandler` interface
2. Include comprehensive error handling
3. Add appropriate logging
4. Update configuration schema if needed
5. Include examples and documentation

## License

This project is provided as-is for demonstration purposes.
