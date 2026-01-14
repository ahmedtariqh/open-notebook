# Open Notebook CrewAI Integration

This directory contains the integration logic to use Open Notebook as a Knowledge Source for CrewAI agents.

## Usage

1. **Prerequisites**: 
   - Ensure your Open Notebook instance is running.
   - Set the `OPEN_NOTEBOOK_AGENT_TOKEN` in your Open Notebook environment and in your Agent's environment.

2. **Integration**:

```python
from crewai import Agent, Task, Crew
from integration.crewai.notebook_source import OpenNotebookSource

# Initialize the source
notebook_source = OpenNotebookSource(
    api_url="http://localhost:8000",
    # api_token="your-token" # Optional if env var is set
)

# Create an agent with the knowledge source
researcher = Agent(
    role='Researcher',
    goal='Research topics using the notebook',
    backstory='You have access to a vast notebook of research.',
    knowledge_sources=[notebook_source],
    verbose=True
)

# ... define tasks and crew
```

## Configuration

- `api_url`: The URL of your Open Notebook API (e.g., `http://localhost:5055`).
- `api_token`: Secure token matching the one configured in Open Notebook (`OPEN_NOTEBOOK_AGENT_TOKEN`).
- `notebook_id`: (Optional) Filter items by a specific notebook ID (e.g., `notebook:abc`).
- `since_timestamp`: (Optional) Only fetch items updated after this ISO timestamp.
- `last_sync_file`: (Optional) Path to a local file that stores the timestamp of the last successful sync. This enables automatic incremental synchronization across agent runs.

## Example with Incremental Sync

```python
from integration.crewai.notebook_source import OpenNotebookSource

# This source will automatically only fetch new notes/sources 
# since the last time it was run by storing the state in .last_sync
notebook_source = OpenNotebookSource(
    api_url="http://localhost:5055",
    notebook_id="notebook:my_project",
    last_sync_file=".last_sync"
)
```
