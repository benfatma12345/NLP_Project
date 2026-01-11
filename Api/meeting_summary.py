import os
import tempfile
import json
from typing import Union
from pydantic import BaseModel
from fastapi import UploadFile
from faster_whisper import WhisperModel
import together
from together import Together
from dotenv import load_dotenv

load_dotenv()

TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY")

# ✅ USE A SERVERLESS MODEL INSTEAD
TOGETHER_MODEL = "mistralai/Mixtral-8x7B-Instruct-v0.1"  # Serverless model
# OR other serverless options:
# - "meta-llama/Llama-2-70b-chat-hf"
# - "Qwen/Qwen1.5-72B-Chat"
# - "togethercomputer/LLaMA-2-7B-32K"

class MeetingSummary(BaseModel):
    general_topic_summary: str
    meeting_minutes: list[str]
    discussed_tasks: list[dict]
    postponed_points: list[str]

def transcribe_audio(file: UploadFile) -> str:
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
        tmp.write(file.file.read())
        tmp_path = tmp.name

    model = WhisperModel("base", compute_type="auto")
    segments, _ = model.transcribe(tmp_path)
    transcription = " ".join(segment.text for segment in segments)

    os.remove(tmp_path)
    return transcription

def summarize_meeting_text(text: str) -> dict:
    prompt = f"""
You are an AI assistant for HR. Summarize the following meeting transcript and return structured insights in JSON format with these keys:
- general_topic_summary (string)
- meeting_minutes (list of key discussion points)
- discussed_tasks (list of dicts with task and assigned_to)
- postponed_points (list of items deferred for future meetings)

Transcript:
{text}

Return only the JSON response.
    """

    try:
        # Method 1: Using the modern API (recommended)
        client = Together(api_key=TOGETHER_API_KEY)
        
        response = client.chat.completions.create(
            model=TOGETHER_MODEL,
            messages=[
                {"role": "system", "content": "You are an HR assistant that summarizes meetings in structured JSON format."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800,
            temperature=0.3,
        )
        
        content = response.choices[0].message.content
        
        # Clean up the response (remove markdown code blocks if present)
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        return json.loads(content)
        
    except Exception as e:
        # Fallback to legacy method if needed
        try:
            response = together.Completion.create(
                prompt=prompt,
                model=TOGETHER_MODEL,
                max_tokens=800,
                temperature=0.3,
            )
            
            content = response['output']['choices'][0]['text']
            
            # Clean up the response
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[1].split("```")[0].strip()
                
            return json.loads(content)
            
        except Exception as e2:
            raise Exception(f"Together AI error: {str(e2)}")