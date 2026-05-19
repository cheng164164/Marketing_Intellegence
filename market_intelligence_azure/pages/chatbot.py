"""
pages/chatbot.py
----------------
Tab 3: Exec Copilot Chatbot
Q&A over processed report text and structured KPI data using Azure OpenAI.
"""

import json
import os

import streamlit as st
from openai import AzureOpenAI
from dotenv import load_dotenv
from core.blob_storage import BlobStorageClient

load_dotenv()

PREBUILT_PROMPTS = [
    "What are the biggest risks right now?",
    "Summarise the latest quarter's performance.",
    "What opportunities should we prioritise?",
    "Compare the last 3 quarters.",
    "Why did revenue change?",
]

SYSTEM_PROMPT = """
You are an executive market intelligence assistant for Komatsu.
Answer questions based strictly on the structured KPI data and report insights provided.
Be concise, factual, and executive-friendly.
If information is not available in the provided data, say so clearly — do not guess.
"""


def render():
    st.markdown(
        "<h2 style='margin:0 0 0.25rem 0;'>Exec Copilot</h2>"
        "<p style='color:#6b7280; margin-bottom:1rem;'>Ask questions about your market reports and KPI trends.</p>",
        unsafe_allow_html=True,
    )

    # Persist conversation across page navigation
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []

    # Load KPI data to ground the chatbot
    kpi_context = _load_kpi_context()

    if not kpi_context:
        st.warning("No processed reports found. Upload a report in the Upload tab first.")
        return

    st.caption(f"Grounded on {len(kpi_context)} report(s) in master dataset.")

    # Prebuilt prompt buttons
    st.write("**Quick prompts:**")
    cols = st.columns(len(PREBUILT_PROMPTS))
    for i, prompt in enumerate(PREBUILT_PROMPTS):
        if cols[i].button(prompt, key=f"preset_{i}"):
            st.session_state["chat_messages"].append({"role": "user", "content": prompt})

    st.divider()

    # Chat history
    for msg in st.session_state["chat_messages"]:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # User input
    if user_input := st.chat_input("Ask a question about your reports..."):
        st.session_state["chat_messages"].append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.write(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                reply = _get_reply(st.session_state["chat_messages"], kpi_context)
            st.write(reply)
            st.session_state["chat_messages"].append({"role": "assistant", "content": reply})

    if st.session_state.get("chat_messages"):
        if st.button("Clear conversation"):
            st.session_state["chat_messages"] = []
            st.rerun()


def _load_kpi_context() -> list[dict]:
    try:
        storage = BlobStorageClient()
        return storage.load_master_dataset()
    except Exception:
        return []


def _get_reply(messages: list[dict], kpi_context: list[dict]) -> str:
    client = AzureOpenAI(
        azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
        api_key=os.getenv("AZURE_OPENAI_API_KEY"),
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-02-01"),
    )

    context_str = json.dumps(kpi_context, indent=2)
    system_with_context = (
        SYSTEM_PROMPT
        + f"\n\nAvailable KPI Data:\n{context_str[:8000]}"
    )

    chat_messages = [{
        "role": "system", "content": system_with_context
    }] + [m for m in messages if m["role"] != "system"]

    response = client.chat.completions.create(
        model=os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME"),
        messages=chat_messages,
        max_completion_tokens=600,
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()
