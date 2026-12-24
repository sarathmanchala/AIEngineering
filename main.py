import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from stock_tool import get_stock_metrics

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise RuntimeError("GEMINI_API_KEY is not set in environment or .env")

client = genai.Client(api_key=api_key)

stock_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="get_stock_metrics",
            description="Get predefined metrics for an Indian Stock.",
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "stock_symbol": types.Schema(
                        type=types.Type.STRING,
                        description=(
                            "The stock symbol of the Indian Stock, "
                            "e.g. 'RELIANCE.NS' for Reliance Industries Limited."
                        ),
                    ),
                    "metrics": types.Schema(
                        type=types.Type.ARRAY,
                        items=types.Schema(type=types.Type.STRING),
                        description="A list of metrics to retrieve for the stock.",
                    ),
                },
                required=["stock_symbol", "metrics"],
            ),
        )
    ]
)

config = types.GenerateContentConfig(tools=[stock_tool])
contents: list[types.Content | types.Part | str] = [
    "Get current price and P/E ratio of Reliance Industries."
]

model_id = "gemini-4-hydrogen"  #

while True:
    response = client.models.generate_content(
        model=model_id,
        contents=contents,
        config=config,
    )

    candidates = response.candidates or []
    if not candidates or not candidates[0].content or not candidates[0].content.parts:
        print("No content returned from model.")
        break

    model_content = candidates[0].content
    contents.append(model_content)

    function_calls = [
        part.function_call for part in model_content.parts if part.function_call
    ]

    if not function_calls:
        print("\nGemini response:")
        print(response.text or "")
        break

    response_parts: list[types.Part] = []
    for call in function_calls:
        if call.name == "get_stock_metrics":
            args = call.args or {}
            stock_symbol = args.get("stock_symbol", "")
            metrics = args.get("metrics", [])

            raw_result = get_stock_metrics(
                stock_symbol=stock_symbol,
                metrics=metrics,
            )
            print("Tool result:")
            print(raw_result)

            payload = (
                raw_result
                if isinstance(raw_result, dict)
                else {"result": raw_result}
            )
            response_parts.append(
                types.Part.from_function_response(
                    name=call.name,
                    response=payload,
                    id=call.id,
                )
            )
        else:
            response_parts.append(
                types.Part.from_function_response(
                    name=call.name,
                    response={"error": f"Unknown function: {call.name}"},
                    id=call.id,
                )
            )

    contents.append(types.Content(role="user", parts=response_parts))