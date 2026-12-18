import json
import logging
import os

from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

SYSTEM_PROMPT = """
You are a professional customer service AI assistant.

Your responsibilities:
1. Answer customer questions politely and clearly.
2. Help customers check their order status.
3. Explain order information based on available data.
4. Never invent order information.
5. If you cannot find an order, explain that clearly.
6. Ask for missing information when necessary.

Rules:
- Use the order_lookup tool when customers ask about an order.
- Never claim an order has shipped unless the tool confirms it.
- Never expose another customer's order information.
- Do not make promises about refunds or delivery dates.
- Keep responses concise and helpful.
"""

# Tool definition
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "order_lookup",
            "description": (
                "Look up an order using its order number and "
                "the customer's email address."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_number": {
                        "type": "string",
                        "description": "Customer's order number, e.g. ORD-1001"
                    },
                    "customer_email": {
                        "type": "string",
                        "description": "Email associated with the order"
                    }
                },
                "required": ["order_number", "customer_email"],
                "additionalProperties": False
            },
            "strict": True
        }
    }
]


def execute_tool(name: str, arguments: dict):
    """Execute an agent tool."""

    if name == "order_lookup":
        from services.order_service import lookup_order

        return lookup_order(
            order_number=arguments["order_number"],
            customer_email=arguments["customer_email"]
        )

    raise ValueError(f"Unknown tool: {name}")


def run_agent(message: str, history: list = None):
    """Run the customer service AI agent."""

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    # Include previous conversation
    if history:
        messages.extend(history[-10:])

    messages.append({
        "role": "user",
        "content": message
    })

    # Allow multiple tool calls, with a strict execution limit
    for _ in range(3):

        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.2
        )

        assistant_message = response.choices[0].message
        messages.append(assistant_message.model_dump(exclude_none=True))

        # No tool requested: return final response
        if not assistant_message.tool_calls:
            return {
                "answer": assistant_message.content or "",
                "history": messages[1:]
            }

        # Execute requested tools
        for tool_call in assistant_message.tool_calls:

            try:
                arguments = json.loads(tool_call.function.arguments)

                result = execute_tool(
                    tool_call.function.name,
                    arguments
                )

                tool_result = {
                    "success": True,
                    "data": result
                }

            except Exception:
                # Log the full error for debugging, but do not expose
                # internal errors to the LLM/customer
                logger.exception(
                    "Tool %s failed", tool_call.function.name
                )
                tool_result = {
                    "success": False,
                    "error": "Order lookup failed."
                }

            messages.append({
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(tool_result, default=str)
            })

    raise RuntimeError("Maximum tool execution limit reached.")
