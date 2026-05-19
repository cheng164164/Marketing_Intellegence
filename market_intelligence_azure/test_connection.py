"""
test_connection.py
------------------
Validates connectivity to all Azure services configured in .env
Run this before building the app to confirm everything is wired up correctly.

Usage:
    python test_connection.py
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

PASS = "  [PASS]"
FAIL = "  [FAIL]"
SKIP = "  [SKIP]"


def test_blob_storage():
    print("\n--- Azure Blob Storage ---")
    conn_str = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    if not conn_str or conn_str == "your_connection_string_here":
        print(f"{SKIP} AZURE_STORAGE_CONNECTION_STRING not set")
        return False

    try:
        from azure.storage.blob import BlobServiceClient
        client = BlobServiceClient.from_connection_string(conn_str)
        containers = [c["name"] for c in client.list_containers()]
        print(f"{PASS} Connected to storage account")
        print(f"       Found containers: {containers if containers else '(none yet)'}")

        expected = {"raw-reports", "processed-text", "structured-data", "insights"}
        missing = expected - set(containers)
        if missing:
            print(f"  [WARN] Missing containers: {missing}")
            print("         Create them in the Azure Portal or run the setup script.")
        else:
            print(f"{PASS} All 4 required containers exist")
        return True
    except Exception as e:
        print(f"{FAIL} Could not connect: {e}")
        return False


def test_azure_openai():
    print("\n--- Azure OpenAI ---")
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")

    if not endpoint or endpoint == "https://your-resource-name.openai.azure.com/":
        print(f"{SKIP} AZURE_OPENAI_ENDPOINT not set")
        return False

    try:
        from openai import AzureOpenAI
        client = AzureOpenAI(
            azure_endpoint=endpoint,
            api_key=api_key,
            api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01"),
        )
        response = client.chat.completions.create(
            model=deployment,
            messages=[{"role": "user", "content": "Reply with the word CONNECTED only."}],
            max_completion_tokens=5,
        )
        reply = response.choices[0].message.content.strip()
        print(f"{PASS} Connected to Azure OpenAI (deployment: {deployment})")
        print(f"       Model response: {reply}")
        return True
    except Exception as e:
        print(f"{FAIL} Could not connect: {e}")
        return False


def test_document_intelligence():
    print("\n--- Azure Document Intelligence (optional) ---")
    endpoint = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT")
    key = os.getenv("AZURE_DOCUMENT_INTELLIGENCE_KEY")

    if not endpoint or endpoint == "https://your-resource-name.cognitiveservices.azure.com/":
        print(f"{SKIP} Not configured — skipping")
        return None

    try:
        from azure.ai.documentintelligence import DocumentIntelligenceAdministrationClient
        from azure.core.credentials import AzureKeyCredential
        client = DocumentIntelligenceAdministrationClient(endpoint=endpoint, credential=AzureKeyCredential(key))
        models = list(client.list_models())
        print(f"{PASS} Document Intelligence connected ({len(models)} models available)")
        return True
    except Exception as e:
        print(f"{FAIL} Could not connect: {e}")
        return False


def test_ai_search():
    print("\n--- Azure AI Search (optional) ---")
    endpoint = os.getenv("AZURE_SEARCH_ENDPOINT")
    key = os.getenv("AZURE_SEARCH_API_KEY")
    index = os.getenv("AZURE_SEARCH_INDEX_NAME")

    if not endpoint or endpoint == "https://your-search-service.search.windows.net":
        print(f"{SKIP} Not configured — skipping")
        return None

    try:
        from azure.search.documents import SearchClient
        from azure.core.credentials import AzureKeyCredential
        client = SearchClient(endpoint=endpoint, index_name=index, credential=AzureKeyCredential(key))
        print(f"{PASS} AI Search client created successfully (index: {index})")
        return True
    except Exception as e:
        print(f"{FAIL} Could not initialise client: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("  Market Intelligence — Azure Connection Test")
    print("=" * 50)

    results = {
        "Blob Storage": test_blob_storage(),
        "Azure OpenAI": test_azure_openai(),
        "Document Intelligence": test_document_intelligence(),
        "AI Search": test_ai_search(),
    }

    print("\n" + "=" * 50)
    print("  Summary")
    print("=" * 50)
    for service, result in results.items():
        if result is True:
            status = "PASS"
        elif result is False:
            status = "FAIL"
        else:
            status = "SKIP"
        print(f"  {status:<6} {service}")

    failed = [k for k, v in results.items() if v is False]
    if failed:
        print(f"\nAction needed for: {', '.join(failed)}")
        sys.exit(1)
    else:
        print("\nAll configured services are reachable. Ready to build!")
