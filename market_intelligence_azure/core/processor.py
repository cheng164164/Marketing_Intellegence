"""
core/processor.py
-----------------
Orchestrates the full report processing pipeline:
  1. Upload raw file to Blob Storage
  2. Extract text
  3. Extract structured KPIs via Azure OpenAI
  4. Generate narrative insights
  5. Persist all outputs to Blob Storage
  6. Upsert record into master_dataset.json
"""

import re
from datetime import datetime

from core.blob_storage import (
    BlobStorageClient,
    CONTAINER_RAW_REPORTS,
    CONTAINER_PROCESSED_TEXT,
    CONTAINER_STRUCTURED_DATA,
    CONTAINER_INSIGHTS,
)
from core.text_extractor import extract_text
from core.kpi_extractor import extract_kpis
from core.insight_generator import generate_insights


def process_report(
    file_bytes: bytes,
    file_name: str,
    report_id: str | None = None,
) -> dict:
    """
    Run the full processing pipeline for an uploaded report file.

    Args:
        file_bytes:  Raw file content.
        file_name:   Original filename (used to detect file type).
        report_id:   Optional explicit ID (e.g. "2026_Q1").
                     If omitted, one is generated from the filename + timestamp.

    Returns:
        The structured KPI record that was saved to master_dataset.json.
    """
    storage = BlobStorageClient()
    report_id = report_id or _make_report_id(file_name)

    # ------------------------------------------------------------------ #
    # Step 1: Store raw file
    # ------------------------------------------------------------------ #
    raw_blob_name = f"{report_id}/{file_name}"
    storage.upload_file(CONTAINER_RAW_REPORTS, raw_blob_name, file_bytes)

    # ------------------------------------------------------------------ #
    # Step 2: Extract text
    # ------------------------------------------------------------------ #
    text = extract_text(file_bytes, file_name)

    text_blob_name = f"{report_id}/extracted_text.txt"
    storage.upload_file(
        CONTAINER_PROCESSED_TEXT,
        text_blob_name,
        text.encode("utf-8"),
    )

    # ------------------------------------------------------------------ #
    # Step 3: Extract structured KPIs
    # ------------------------------------------------------------------ #
    kpi_record = extract_kpis(text, report_id)

    kpi_blob_name = f"{report_id}/kpis.json"
    storage.write_json(CONTAINER_STRUCTURED_DATA, kpi_blob_name, kpi_record)

    # ------------------------------------------------------------------ #
    # Step 4: Generate insights using the full cumulative dataset
    # ------------------------------------------------------------------ #
    all_records = storage.load_master_dataset()
    # Include the new record in the insight pass (not yet saved to master)
    all_records_with_new = [
        r for r in all_records if r.get("report_id") != report_id
    ] + [kpi_record]
    all_records_with_new.sort(key=lambda r: r.get("date", ""))

    insights = generate_insights(all_records_with_new)
    kpi_record["insights"] = insights

    insights_blob_name = f"{report_id}/insights.json"
    storage.write_json(CONTAINER_INSIGHTS, insights_blob_name, insights)

    # ------------------------------------------------------------------ #
    # Step 5: Upsert into master dataset
    # ------------------------------------------------------------------ #
    storage.upsert_report_record(kpi_record)

    return kpi_record


def _make_report_id(file_name: str) -> str:
    """Generate a slug-style report ID from the filename + current timestamp."""
    base = file_name.rsplit(".", 1)[0]
    slug = re.sub(r"[^\w]+", "_", base).strip("_").lower()
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    return f"{slug}_{timestamp}"
