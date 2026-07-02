import os
import json
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Load environment variables
load_dotenv()

# Initialize Gemini Client
# It automatically picks up GEMINI_API_KEY from the environment
api_key = os.getenv("GEMINI_API_KEY")

try:
    client = genai.Client(api_key=api_key) if api_key else None
except Exception as e:
    print(f"Warning: Failed to initialize Gemini Client: {e}")
    client = None

DEFAULT_MODEL = "gemini-2.5-flash"

def call_gemini_with_fallback(prompt, schema, fallback_func, model=DEFAULT_MODEL, **fallback_args):
    """
    Calls the Gemini API with Structured Outputs (JSON Schema).
    If the API fails (e.g. network error, missing key), falls back to the deterministic logic.
    
    Args:
        prompt (str): The prompt to send to Gemini.
        schema (dict or Type): The Pydantic model or JSON schema to enforce structure.
        fallback_func (callable): The function to call if Gemini fails.
        model (str): The Gemini model to use.
        **fallback_args: Arguments to pass to the fallback function.
        
    Returns:
        The parsed JSON result as a dictionary/object if successful, or the fallback result.
    """
    if not client:
        print("Gemini client not initialized. Using fallback.")
        return fallback_func(**fallback_args)
        
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=schema,
                temperature=0.2
            )
        )
        return json.loads(response.text)
    except Exception as e:
        print(f"Gemini API Error: {e}. Using fallback logic.")
        return fallback_func(**fallback_args)
