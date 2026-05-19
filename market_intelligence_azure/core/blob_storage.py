"""
core/blob_storage.py
--------------------
Handles all Azure Blob Storage operations for the app.
"""

import json
import os
from io import BytesIO

from azure.storage.blob import BlobServiceClient
from dotenv import load_dotenv

load_dotenv()

# Container names matching the architecture
CONTAINER_RAW_REPORTS = "raw-reports"
CONTAINER_PROCESSED_TEXT = "processed-text"
CONTAINER_STRUCTURED_DATA = "structured-data"
CONTAINER_INSIGHTS = "insights"

MASTER_DATASET_BLOB = "master_dataset.json"


class BlobStorageClient:
    def __init__(self):
        conn_str = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        if not conn_str:
            raise ValueError("AZURE_STORAGE_CONNECTION_STRING not set in .env")
        self._client = BlobServiceClient.from_connection_string(conn_str)

    def upload_file(self, container: str, blob_name: str, data: bytes, overwrite: bool = True) -> str:
        """Upload raw bytes to a container. Returns the blob URL."""
        container_client = self._client.get_container_client(container)
        container_client.upload_blob(name=blob_name, data=data, overwrite=overwrite)
        return f"{self._client.url}{container}/{blob_name}"

    def download_blob(self, container: str, blob_name: str) -> bytes:
        """Download a blob and return raw bytes."""
        blob_client = self._client.get_blob_client(container=container, blob=blob_name)
        return blob_client.download_blob().readall()

    def read_json(self, container: str, blob_name: str) -> dict | list:
        """Download a JSON blob and parse it."""
        raw = self.download_blob(container, blob_name)
        return json.loads(raw.decode("utf-8"))

    def write_json(self, container: str, blob_name: str, data: dict | list) -> None:
        """Serialise data to JSON and upload."""
        payload = json.dumps(data, indent=2, ensure_ascii=False).encode("utf-8")
        self.upload_file(container, blob_name, payload, overwrite=True)

    def blob_exists(self, container: str, blob_name: str) -> bool:
        """Check whether a blob exists without downloading it."""
        blob_client = self._client.get_blob_client(container=container, blob=blob_name)
        return blob_client.exists()

    def list_blobs(self, container: str, prefix: str = "") -> list[str]:
        """Return a list of blob names in a container, optionally filtered by prefix."""
        container_client = self._client.get_container_client(container)
        return [b.name for b in container_client.list_blobs(name_starts_with=prefix)]

    # ------------------------------------------------------------------
    # Master dataset helpers
    # ------------------------------------------------------------------

    def load_master_dataset(self) -> list[dict]:
        """Load the cumulative structured dataset. Returns [] if not yet created."""
        if not self.blob_exists(CONTAINER_STRUCTURED_DATA, MASTER_DATASET_BLOB):
            return []
        return self.read_json(CONTAINER_STRUCTURED_DATA, MASTER_DATASET_BLOB)

    def save_master_dataset(self, records: list[dict]) -> None:
        """Persist the full list of report records to master_dataset.json."""
        self.write_json(CONTAINER_STRUCTURED_DATA, MASTER_DATASET_BLOB, records)

    def upsert_report_record(self, record: dict) -> None:
        """
        Add or replace a record in master_dataset.json keyed by report_id.
        This keeps the dataset cumulative — each processed report is one entry.
        """
        records = self.load_master_dataset()
        # Replace existing entry if report_id already present
        records = [r for r in records if r.get("report_id") != record.get("report_id")]
        records.append(record)
        # Keep chronological order
        records.sort(key=lambda r: r.get("date", ""))
        self.save_master_dataset(records)

    # ------------------------------------------------------------------
    # Dashboard views helpers
    # ------------------------------------------------------------------

    VIEWS_BLOB = "dashboard_views.json"

    def load_dashboard_views(self) -> dict:
        """
        Load saved dashboard views.
        Returns a dict keyed by view name:
          { "My View": { "metrics": [...], "show_insights": True, ... } }
        """
        if not self.blob_exists(CONTAINER_STRUCTURED_DATA, self.VIEWS_BLOB):
            return {}
        return self.read_json(CONTAINER_STRUCTURED_DATA, self.VIEWS_BLOB)

    def save_dashboard_views(self, views: dict) -> None:
        """Persist all dashboard views."""
        self.write_json(CONTAINER_STRUCTURED_DATA, self.VIEWS_BLOB, views)

    def upsert_dashboard_view(self, name: str, config: dict) -> None:
        """Save or overwrite a single named view."""
        views = self.load_dashboard_views()
        views[name] = config
        self.save_dashboard_views(views)

    def delete_dashboard_view(self, name: str) -> None:
        """Delete a named view if it exists."""
        views = self.load_dashboard_views()
        views.pop(name, None)
        self.save_dashboard_views(views)
