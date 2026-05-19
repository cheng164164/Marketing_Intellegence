"""
core/kpi_extractor.py
---------------------
Uses Azure OpenAI to extract structured KPIs from report text.
Returns a validated dict matching the master_dataset schema.
"""

import json
import os

from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """
You are a financial and market intelligence analyst.
Your job is to extract structured KPIs from a market or economic report.

Return ONLY a valid JSON object — no markdown, no explanation.

Schema:
{
  "report_id": "<string — provided by caller, do not change>",
  "date": "<YYYY-QN or YYYY-MM format, e.g. 2026-Q1>",
  "region": "<string, e.g. Global / North America / Asia Pacific>",
  "report_title": "<short title inferred from the report>",
  "metrics": {
    "revenue": <number or null>,
    "revenue_unit": "<USD millions / USD billions / etc or null>",
    "market_share": <percentage as float e.g. 12.3, or null>,
    "demand_index": <number or null>,
    "cost_index": <number or null>,
    "units_sold": <number or null>,
    "operating_margin": <percentage as float or null>,
    "yoy_growth": <percentage as float or null>
  },
  "key_themes": ["<theme 1>", "<theme 2>"],
  "risks": ["<risk 1>", "<risk 2>"],
  "opportunities": ["<opportunity 1>", "<opportunity 2>"]
}

Rules:
- Use null for any metric not mentioned in the report — do not guess.
- key_themes, risks, opportunities should each have 2–5 concise bullet points.
- Keep all string values short (under 100 characters).
- report_id must remain exactly as provided in the user message.
"""


def extract_kpis(text: str, report_id: str) -> dict:
    """
    Send report text to Azure OpenAI and return a structured KPI dict.
    Raises ValueError if the response cannot be parsed as valid JSON.
    """
    client = _get_client()

    # Truncate very long documents to avoid token limits (~12k chars ≈ ~3k tokens)
    truncated_text = text[:12000] if len(text) > 12000 else text

    user_message = f"report_id: {report_id}\n\n---\n\n{truncated_text}"

    response = client.chat.completions.create(
        model=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        max_completion_tokens=1000,
        temperature=0,  # deterministic for structured extraction
    )

    raw = response.choices[0].message.content.strip()

    # Strip markdown code fences if the model adds them despite instructions
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"OpenAI returned non-JSON content: {e}\n\nRaw response:\n{raw}")

    # Ensure report_id is not overwritten
    data["report_id"] = report_id
    return data


def _get_client() -> AzureOpenAI:
    return AzureOpenAI(
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01"),
    )
