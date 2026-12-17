
import json
import requests

from app.core.config import get_settings
from app.schemas.resume_schema import ResumeProfile

settings = get_settings()
OLLAMA_URL = f"{settings.ollama_url}/api/chat"
MODEL = settings.ollama_extract_model


def extract_skills(resume_text):

    prompt = f"""
You are an expert resume information extraction system.

Extract information ONLY from the supplied resume.
Do not invent skills, qualifications, projects or experience.
If information is unavailable, return null for strings
and empty arrays for lists.

Extract the following fields:

- name
- email
- phone
- education
- technical_skills
- programming_languages
- frameworks
- databases
- cloud_technologies
- tools
- soft_skills
- certifications
- projects
- experience

Rules:
1. Return valid JSON only.
2. Use the exact field names.
3. Do not add explanations.
4. Avoid duplicate skills.
5. Keep skill names concise.

RESUME:
{resume_text}
"""

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": prompt
            }
        ],
        "format": ResumeProfile.model_json_schema(),
        "stream": False,
        "options": {
            "temperature": 0
        }
    }

    response = requests.post(
        OLLAMA_URL,
        json=payload,
        timeout=180
    )

    response.raise_for_status()

    result = response.json()

    content = result["message"]["content"]

    data = json.loads(content)

    profile = ResumeProfile.model_validate(data)

    return profile
