import os
import requests
import json
import asyncio
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("NVIDIA_API_KEY")
INVOKE_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

if not API_KEY:
    print("WARNING: NVIDIA_API_KEY not set. LLM calls will fail.")

async def call_llm(messages: list, temperature: float = 0.2) -> str:
    """
    Calls the NVIDIA LLM API.
    """
    if not API_KEY:
        return "Error: NVIDIA_API_KEY not set."

    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "application/json"
    }

    payload = {
        "model": "moonshotai/kimi-k2.5",
        "messages": messages,
        "max_tokens": 1024,
        "temperature": temperature,
        "top_p": 1.00,
        "stream": False
    }

    def _make_request():
        try:
            response = requests.post(INVOKE_URL, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"LLM Request Error: {e}")
            if hasattr(e, 'response') and e.response:
                print(f"Response: {e.response.text}")
            return None

    # Run in thread to avoid blocking event loop
    response_json = await asyncio.to_thread(_make_request)

    if response_json and 'choices' in response_json:
        content = response_json['choices'][0]['message']['content']
        return content
    return "Error calling LLM or empty response."
