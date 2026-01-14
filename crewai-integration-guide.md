# CrewAI Integration Guide: Open Notebook Knowledge Base

This guide explains how to use **Open Notebook** as a dynamic, incremental knowledge base for your **CrewAI** agents.

## Features
- **Project Specific**: Filter knowledge by notebook ID.
- **Full Content**: Syncs both user-written notes and processed sources.
- **Incremental Sync**: Only fetches new or updated content since the last run.
- **Markdown Optimized**: Automatically converts rich content to Markdown for better LLM performance and token savings.

---

## 1. Open Notebook Setup

### Set Agent Token
To secure the export endpoint, you must set an API token in your `.env` file:

```env
OPEN_NOTEBOOK_AGENT_TOKEN=your_secure_random_token_here
```

Restart your Open Notebook instance after setting this.

### Identify Notebook IDs (Optional)
If you want to limit an agent's knowledge to a specific notebook, find the ID in the URL of your Open Notebook frontend or via the API. It usually looks like `notebook:xxx`.

---

## 2. CrewAI Environment Setup

Ensure you have `crewai` and `requests` installed in your Python environment:

```bash
pip install crewai requests
```

Set the environment variable for the agent token in your script or shell:

```bash
export OPEN_NOTEBOOK_AGENT_TOKEN=your_secure_random_token_here
```

---

## 3. Implementation Example

Use the `OpenNotebookSource` class provided in `integration/crewai/notebook_source.py`.

### Basic Integration

```python
from crewai import Agent, Task, Crew
from integration.crewai.notebook_source import OpenNotebookSource

# Initialize the Open Notebook source
notebook_source = OpenNotebookSource(
    api_url="http://your-notebook-api:5055",
    notebook_id="notebook:project_alpha" # Optional: omit to fetch everything
)

# Create an agent with the knowledge source
researcher = Agent(
    role='Research Assistant',
    goal='Synthesize information from the internal knowledge base',
    backstory='You are a specialist in analyzing internal project documentation.',
    knowledge_sources=[notebook_source],
    verbose=True
)
```

### Advanced: Automatic Incremental Sync
To avoid re-embedding everything every time the agent runs, use the `last_sync_file` parameter.

```python
notebook_source = OpenNotebookSource(
    api_url="http://localhost:5055",
    last_sync_file=".open_notebook_sync" # Stores the timestamp of the last fetch
)
```
The source will:
1. Check `.open_notebook_sync` for a timestamp.
2. Fetch only items updated *after* that timestamp.
3. Update the file with the latest timestamp from the new documents.

---

## 4. API Reference: `/api/agent/export`

If you want to build your own connector, the endpoint supports:

| Parameter | Type | Description |
| :--- | :--- | :--- |
| `notebook_id` | `string` | Filter by specific notebook. |
| `since_timestamp` | `ISO8601` | Filter by `updated_at > timestamp`. |

**Header**: `Authorization: Bearer <OPEN_NOTEBOOK_AGENT_TOKEN>`

---

## Troubleshooting

### 503 Service Unavailable
Ensure `OPEN_NOTEBOOK_AGENT_TOKEN` is set in the server environment.

### 401 Unauthorized
Verify the `Authorization` header matches the server's token.

### No content fetched
Check if the `notebook_id` is correct or if there is new content since the `since_timestamp` (if using sync file).
