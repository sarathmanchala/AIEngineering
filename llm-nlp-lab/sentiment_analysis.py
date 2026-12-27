import os
import json

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

models = [model.strip() for model in os.getenv("GEMINI_MODELS", "").split(",") if model.strip()]

if not models:
    raise ValueError("No models provided")

MODEL = models[0]

SENTIMENT_LABELS = {"positive", "negative", "neutral"}

EMOTION_LABELS = {
    "joy",
    "sadness",
    "anger",
    "fear",
    "surprise",
    "disgust",
    "anticipation",
    "trust",
    "excitement",
    "uncertainty"
}


def build_prompt(sentence):
    system_instruction = f"""
        You are an expert sentiment and emotion analysis system.
        Analyze the following sentence:{sentence}

        Perform TWO independent analyses.
        
        TASK 1: SENTIMENT CLASSIFICATION
        
        Classify the overall sentiment into exactly one category:
        - positive
        - negative
        - neutral
        
        Neutral means the sentence does not clearly express
        positive or negative sentiment.
        
        Return a confidence score between 0 and 1 representing
        your estimated confidence in the sentiment classification.
        
        TASK 2: MULTI-LABEL EMOTION CLASSIFICATION
        
        Identify all emotions meaningfully expressed in the sentence.
        
        Use only these emotion labels:
        - joy
        - sadness
        - anger
        - fear
        - surprise
        - disgust
        - anticipation
        - trust
        - excitement
        - uncertainty
        
        A sentence may express multiple emotions.
        
        For each detected emotion, return an individual score
        between 0 and 1 representing its estimated intensity.
        
        Do not include emotions that are not meaningfully expressed.
        
        If no clear emotion is expressed, return an empty list.
        
        TASK 3: EXPLANATION
        
        Briefly explain why you selected the sentiment and emotions.
        
        IMPORTANT RULES:
        1. Do not confuse sentiment with emotion.
        2. A neutral sentence can express emotions.
        3. Do not invent emotions based on assumptions.
        4. All scores must be between 0 and 1.
        5. Return only valid JSON.
        6. Do not include Markdown code fences.
        
        Expected JSON structure:
        
        {{
            "sentiment": {{
                "label": "neutral",
                "confidence": 0.91
            }},
            "emotions": [
                {{
                    "label": "anticipation",
                    "score": 0.82
                }}
            ],
            "explanation": "The sentence expresses expectation about a future event."
        }}"""
    return system_instruction


def validate_result(result):
    if not isinstance(result, dict):
        raise ValueError("Response must be a JSON object.")

    sentiment = result.get("sentiment")

    if not isinstance(sentiment, dict):
        raise ValueError("Invalid sentiment structure.")

    sentiment_label = sentiment.get("label")
    confidence = sentiment.get("confidence")

    if sentiment_label not in SENTIMENT_LABELS:
        raise ValueError("Invalid sentiment label.")

    if (
            isinstance(confidence, bool)
            or not isinstance(confidence, (int, float))
            or not 0 <= confidence <= 1
    ):
        raise ValueError("Invalid sentiment confidence.")

    emotions = result.get("emotions")

    if not isinstance(emotions, list):
        raise ValueError("Emotions must be a list.")

    seen_emotions = set()

    for emotion in emotions:

        if not isinstance(emotion, dict):
            raise ValueError("Invalid emotion structure.")

        label = emotion.get("label")
        score = emotion.get("score")

        if label not in EMOTION_LABELS:
            raise ValueError(f"Invalid emotion label: {label}")

        if label in seen_emotions:
            raise ValueError(f"Duplicate emotion: {label}")

        seen_emotions.add(label)

        if (
                isinstance(score, bool)
                or not isinstance(score, (int, float))
                or not 0 <= score <= 1
        ):
            raise ValueError(f"Invalid score for emotion: {label}")

    explanation = result.get("explanation")

    if not isinstance(explanation, str) or not explanation.strip():
        raise ValueError("Explanation must be a non-empty string.")

    return result

def analyze_sentiment(sentence):

    if not isinstance(sentence, str) or not sentence.strip():
        raise ValueError("Please provide a valid sentence.")

    prompt = build_prompt(sentence)

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        )
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    result = json.loads(response.text)

    return validate_result(result)


if __name__ == "__main__":

    sentence = input("Enter a sentence: ")
    print("**********Starting Analysis***********")
    try:
        result = analyze_sentiment(sentence)

        print("\nAnalysis Result:")
        print(json.dumps(result, indent=4))

    except (ValueError, json.JSONDecodeError) as error:
        print(f"Analysis error: {error}")

    except Exception as error:
        print(f"Unexpected error: {error}")
