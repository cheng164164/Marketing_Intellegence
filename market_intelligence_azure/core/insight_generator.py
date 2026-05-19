"""
core/insight_generator.py
-------------------------
Uses Azure OpenAI to generate narrative insights from structured KPI data.
Produces executive-readable summaries, trend commentary, and warnings.
"""

import os

from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """
You are a senior market intelligence analyst preparing a briefing for an executive audience.
Given one or more structured KPI records, generate a concise narrative insight report.

Return ONLY a valid JSON object — no markdown, no explanation.

Schema:
{
  "executive_summary": "<2-3 sentence high-level summary of the current state>",
  "trend_commentary": "<2-3 sentences describing the direction of key metrics over time>",
  "warnings": ["<risk or negative signal 1>", "<risk or negative signal 2>"],
  "opportunities": ["<positive signal or market gap 1>", "<positive signal or market gap 2>"],
  "recommended_actions": ["<short action 1>", "<short action 2>"]
}

Rules:
- Be factual — only reference metrics present in the data.
- Use plain business English, no jargon.
- Keep each string under 200 characters.
- warnings and opportunities: 2–4 items each.
- recommended_actions: 2–3 items.
"""


def generate_insights(records: list[dict]) -> dict:
    """
    Generate narrative insights from a list of structured KPI records.
    Pass all available records so the LLM can identify trends across time.
    """
    client = _get_client()

    import json
    data_str = json.dumps(records, indent=2)
    # Truncate if too large
    if len(data_str) > 10000:
        data_str = data_str[:10000] + "\n... (truncated)"

    response = client.chat.completions.create(
        model=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": data_str},
        ],
        max_completion_tokens=800,
        temperature=0.3,
    )

    raw = response.choices[0].message.content.strip()

    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"OpenAI returned non-JSON content: {e}\n\nRaw:\n{raw}")


def _get_client() -> AzureOpenAI:
    return AzureOpenAI(
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01"),
    )
