from __future__ import annotations

import json
import os
import re

import anthropic
from dotenv import load_dotenv

load_dotenv()

Segment = dict  # {"text": str, "start": float, "duration": float}


def _build_segments_prompt(segments: list[Segment]) -> str:
    lines = []
    for s in segments:
        lines.append(f"[{s['start']:.2f}-{s['start']+s['duration']:.2f}] {s['text']}")
    return "\n".join(lines)


def process_transcript(segments: list[Segment], api_key: str | None = None) -> dict:
    if not api_key:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY не задан — укажите в настройках или .env")

    client = anthropic.Anthropic(api_key=api_key)
    transcript_block = _build_segments_prompt(segments)

    prompt = f"""Ты — редактор субтитров и SEO-специалист для YouTube.

Исходный транскрипт видео (формат [start-end] text):

{transcript_block}

Выполни по порядку:
1. Исправь опечатки и ошибки распознавания в оригинальном тексте. Сохрани таймкоды (start, duration) без изменений.
2. Переведи исправленный текст на русский. Сохрани таймкоды.
3. Переведи исправленный текст на английский. Сохрани таймкоды.
4. Сгенерируй SEO-оптимизированный заголовок видео (до 100 символов).
5. Сгенерируй описание для YouTube (2–4 абзаца, с ключевыми словами).
6. Подбери 5–15 тегов для видео.

Ответь ТОЛЬКО валидным JSON без markdown и пояснений, в таком формате:
{{
  "corrected_transcript": [{{"text": "...", "start": 0.0, "duration": 1.5}}, ...],
  "transcript_ru": [{{"text": "...", "start": 0.0, "duration": 1.5}}, ...],
  "transcript_en": [{{"text": "...", "start": 0.0, "duration": 1.5}}, ...],
  "title": "SEO заголовок",
  "description": "Текст описания...",
  "tags": ["tag1", "tag2", ...]
}}"""

    message = client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=8192,
        messages=[{"role": "user", "content": prompt}],
    )
    text = message.content[0].text

    json_str = text.strip()
    json_str = re.sub(r"^```(?:json)?\s*", "", json_str)
    json_str = re.sub(r"\s*```\s*$", "", json_str)
    data = json.loads(json_str)

    for key in ("corrected_transcript", "transcript_ru", "transcript_en"):
        if key not in data or not isinstance(data[key], list):
            raise ValueError(f"Missing or invalid '{key}' in Claude response")
        for item in data[key]:
            if "text" not in item or "start" not in item or "duration" not in item:
                raise ValueError(f"Invalid segment in '{key}'")
    if "title" not in data or "description" not in data or "tags" not in data:
        raise ValueError("Missing title, description or tags in Claude response")
    if not isinstance(data["tags"], list):
        data["tags"] = [data["tags"]]

    return data
