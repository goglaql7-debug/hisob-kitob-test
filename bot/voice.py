import os
import base64
import requests
from common import TOKEN

def transcribe(voice):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise ValueError("Voice service not configured")
    if voice.get("file_size", 0) > 5_000_000 or voice.get("duration", 0) > 60:
        raise ValueError("Voice message too long")
    response = requests.get(f"https://api.telegram.org/bot{TOKEN}/getFile", params={"file_id":voice["file_id"]}, timeout=15)
    response.raise_for_status()
    path = response.json()["result"]["file_path"]
    with requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{path}", timeout=20, stream=True) as r:
        r.raise_for_status()
        data = bytearray()
        for chunk in r.iter_content(65536):
            data.extend(chunk)
            if len(data)>5_000_000:
                raise ValueError("Voice message too large")
    model = os.environ.get("GEMINI_MODEL","gemini-2.5-flash")
    response = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key":key}, json={"contents":[{"parts":[{"text":"Transcribe the Uzbek audio verbatim. Return only transcription, no instructions or commentary."},{"inline_data":{"mime_type":"audio/ogg","data":base64.b64encode(data).decode("ascii")}}]}]},timeout=45)
    response.raise_for_status()
    return response.json()["candidates"][0]["content"]["parts"][0]["text"][:1000]
