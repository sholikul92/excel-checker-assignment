import os
import json
from google import genai
from google.genai.errors import APIError
from dotenv import load_dotenv

load_dotenv()

try:
  client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
except Exception as e:
  print(f"Failed to initialize Gemini Client : ", {e})
  client = None

def get_gemini_client():
  return client

def call_gemini_api(prompt: str, output_mime_type="application/json"):
  gemini_client = get_gemini_client()
  if not gemini_client:
    return None
  
  try:
    response = gemini_client.models.generate_content(
      model="gemini-2.5-flash",
      contents=prompt,
      config=genai.types.GenerateContentConfig(response_mime_type=output_mime_type)
    )

    if output_mime_type == "application/json":
      json_string = response.text.strip().lstrip('`').rstrip('`').strip('json').strip()
      return json.loads(json_string)
    
    return response.text

  except APIError as e:
    print(f"Gemini API Error: ", {e})
    return None
  except json.JSONDecodeError as e:
    print(f"JSON Decode Error (Raw Response): ", {response.text})
    return None
  except Exception as e:
    print(f"GEneral Client Error: ",{e})
    return None