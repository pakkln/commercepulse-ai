import os
import time
from pathlib import Path

from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]


def get_client():
    load_dotenv(ROOT / ".env")
    key = os.getenv("GEMINI_API_KEY")
    if not key or not key.strip():
        raise ValueError("GEMINI_API_KEY not found. Set it in .env or your environment.")

    from google import genai

    return genai.Client(api_key=key)


def is_transient(error):
    from google.genai.errors import APIError

    return isinstance(error, APIError) and (
        error.code == 429 or error.code in (500, 502, 503, 504)
    )


def generate_content(client, **kwargs):
    for attempt in range(3):
        try:
            return client.models.generate_content(**kwargs)
        except Exception as error:
            if attempt == 2 or not is_transient(error):
                raise
            time.sleep(2 ** attempt)
