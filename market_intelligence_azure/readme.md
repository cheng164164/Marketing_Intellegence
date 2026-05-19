# Komatsu Market Intelligence POC (4–6 Weeks)

## Overview

This solution provides an executive-friendly application that:

* Ingests market/economic reports
* Extracts structured KPIs
* Generates insights and trends
* Displays a cumulative dashboard
* Enables a chatbot for Q&A over reports and metrics

The architecture is designed for rapid implementation using Azure services without requiring SQL.

---

## Core Design Principles

* Use **Blob Storage as the primary data layer**
* Store structured data as **JSON (lightweight database alternative)**
* Separate **data (metrics)** from **narrative (LLM insights)**
* Use **deterministic logic for trends**, LLMs for explanations

---

## Architecture Components

### 1. Data Ingestion Layer

* User uploads reports (PDF, PPT, CSV)
* Stored in Azure Blob Storage

**Storage Path:**

```
/raw-reports/
```

---

### 2. Processing Engine

Triggered manually (button) or via Azure Function.

#### Steps:

1. Extract text

   * Azure Document Intelligence OR Python PDF parser
2. KPI Extraction

   * Azure OpenAI extracts structured metrics
3. Insight Generation

   * LLM generates summaries, trends, warnings

#### Outputs:

```
/processed-text/
/structured-data/
/insights/
```

---

### 3. Data Storage Design

#### Blob Containers

```
/raw-reports/
/processed-text/
/structured-data/
/insights/
```

#### Example Structured JSON

```json
{
  "report_id": "2026_Q1",
  "date": "2026-Q1",
  "region": "Global",
  "metrics": {
    "revenue": 12345,
    "market_share": 12.3,
    "demand_index": 98,
    "cost_index": 105
  }
}
```

#### Master Dataset

```
/structured-data/master_dataset.json
```

---

### 4. Trend & Analytics Engine

* Load structured JSON data
* Convert to DataFrame
* Compute:

  * QoQ / YoY changes
  * Threshold-based alerts

#### Traffic Light Logic Example

* Revenue ↓ >5% → 🔴
* Flat → 🟡
* Growth → 🟢

---

### 5. Dashboard (Streamlit)

#### Sections:

* Executive Summary
* KPI Trends (charts)
* Traffic Light Scorecard
* Warnings (Risk signals)
* Opportunities (market gaps)

---

### 6. Chatbot (Exec Copilot)

#### Powered by:

* Azure OpenAI
* Optional: Azure AI Search (RAG)

#### Data Sources:

* Processed report text
* Structured KPI data

#### Example Queries:

* "Why did revenue drop?"
* "What are the biggest risks?"
* "Compare last 3 quarters"

---

## Application Structure

### Tab 1: Dashboard

* Trends
* KPI scorecards
* Insights

### Tab 2: Upload

* Upload report
* Process trigger
* View/edit extracted metrics

### Tab 3: Chatbot

* Ask questions
* Prebuilt prompts

---

## Technology Stack

### Frontend

* Streamlit

### Backend

* Python

### Azure Services

* Azure Blob Storage
* Azure OpenAI
* Azure Document Intelligence (optional)
* Azure Functions (optional)
* Azure AI Search (optional)

---

## Data Flow

1. User uploads report
2. File stored in Blob
3. Processing engine extracts:

   * Text
   * KPIs
   * Insights
4. Structured data updated
5. Dashboard refreshes with cumulative trends
6. Chatbot uses stored data for Q&A

---

## Architecture Diagram (Mermaid)

```mermaid
graph TD

A[User Uploads Report] --> B[Azure Blob Storage: Raw Reports]

B --> C[Processing Engine]

C --> D[Text Extraction]
C --> E[KPI Extraction via Azure OpenAI]
C --> F[Insight Generation]

D --> G[Processed Text Storage]
E --> H[Structured Data JSON]
F --> I[Insights Storage]

H --> J[Master Dataset]

J --> K[Trend Engine]
K --> L[Dashboard]

G --> M[Chatbot]
J --> M
I --> M

M --> N[User Chat Interface]
L --> O[Executive Dashboard UI]
```

---

## Risks & Mitigations

### 1. Inconsistent Report Formats

* Mitigation: Start with standardized reports

### 2. Extraction Errors

* Mitigation: Add manual correction UI

### 3. Chatbot Hallucination

* Mitigation: Ground responses with structured data

---

## Expected Outcome (POC)

* Upload report → automatic processing
* Dashboard updates with trends
* Traffic light indicators highlight risks
* Chatbot answers executive questions

---

## Future Enhancements

* Add SQL / data warehouse
* Integrate real-time data sources
* Advanced forecasting models
* Automated report ingestion pipelines

---

## Summary

This architecture enables a fast, scalable POC using Azure services while delivering high executive value through:

* Clear insights
* Trend visibility
* Interactive exploration via chatbot
