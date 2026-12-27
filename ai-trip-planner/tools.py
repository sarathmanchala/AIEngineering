import os

from dotenv import load_dotenv
from google import genai
from google.genai import errors


def collect_preferences(
        budget,
        duration,
        travel_type,
        weather,
        interests,
        starting_location,
        country
):
    preferences = {
        "budget": budget,
        "duration": duration,
        "travel_type": travel_type,
        "weather": weather,
        "interests": interests,
        "starting_location": starting_location,
        "country": country
    }
    return preferences

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def recommend_destination(preferences):
    system_prompt = f"""You are an experienced travel recommendation assistant.

    Based on the following user preferences, recommend
    exactly three suitable travel destinations.

    User preferences:
    {preferences}

    For each destination provide:

    1. Destination name
    2. Why it matches the user's preferences
    3. Suggested activities
    4. Estimated budget category
    5. Best reason to visit

    Consider the user's starting location and travel duration.

    Do not invent precise travel costs or claim live availability.
    Return a clear, readable response."""
    return generate_with_fallback(system_prompt)

def generate_with_fallback(prompt):
    models = os.getenv("GEMINI_MODELS", "").split(",")
    aliases = os.getenv("GEMINI_MODEL_ALIASES", "").split(",")

    models = [model.strip() for model in models if model.strip()]
    aliases = [alias.strip() for alias in aliases if alias.strip()]

    if not models:
        raise ValueError("No Gemini models configured in .env")
    
    retryable_errors = [408, 429, 500, 502, 503, 504]
    last_error = None

    for index, model in enumerate(models):
        alias = aliases[index] if index < len(aliases) else model

        print(f"Our expert {alias} is starting work...")

        yield alias, None

        received_text = False

        try:
            response_stream = client.models.generate_content_stream(model=model, contents=prompt)
            for chunk in response_stream:
                received_text = True
                yield alias, chunk.text

            print(f"Successfully generated with: {alias}")
            return

        except errors.APIError as error:
            last_error = error

            if error.code not in retryable_errors:
                raise

            if received_text:
                raise RuntimeError(f"{alias} stopped responding after partial generation.") from error

            print(f"{alias} unavailable. Trying next model...")

        raise RuntimeError("All configured Gemini models are currently unavailable.") from last_error