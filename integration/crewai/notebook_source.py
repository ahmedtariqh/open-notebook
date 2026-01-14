from typing import List, Optional, Any
import requests
import os
from crewai.knowledge.source.base_knowledge_source import BaseKnowledgeSource
from pydantic import Field

class OpenNotebookSource(BaseKnowledgeSource):
    """
    A CrewAI Knowledge Source that connects to an Open Notebook instance.
    """
    api_url: str = Field(..., description="Base URL of the Open Notebook instance")
    api_token: Optional[str] = Field(None, description="The Agent API Token")
    since_timestamp: Optional[str] = Field(None, description="ISO timestamp to fetch only recent items")
    notebook_id: Optional[str] = Field(None, description="Optional notebook ID to filter items")
    last_sync_file: Optional[str] = Field(None, description="Path to a file to store the last sync timestamp")

    def validate_content(self) -> Any:
        """Validate configuration."""
        if not self.api_url:
            raise ValueError("api_url is required")
        return True

    def add(self) -> None:
        """Fetch content and add to knowledge base."""
        content_list = self.load_content()
        for content in content_list:
            new_chunks = self._chunk_text(content)
            self.chunks.extend(new_chunks)
        self._save_documents()

    def load_content(self) -> List[str]:
        """
        Fetch items from Open Notebook.
        """
        token = self.api_token or os.environ.get("OPEN_NOTEBOOK_AGENT_TOKEN")
        if not token:
             raise ValueError("API Token is required. Set it in init or OPEN_NOTEBOOK_AGENT_TOKEN env var.")
             
        endpoint = f"{self.api_url.rstrip('/')}/api/agent/export"
        headers = {"Authorization": f"Bearer {token}"}
        
        params = {}
        if self.notebook_id:
            params["notebook_id"] = self.notebook_id
            
        since = self.since_timestamp
        if not since and self.last_sync_file and os.path.exists(self.last_sync_file):
            try:
                with open(self.last_sync_file, "r") as f:
                    since = f.read().strip()
            except Exception as e:
                print(f"Warning: Could not read last_sync_file: {e}")
        
        if since:
            params["since_timestamp"] = since
            
        try:
            response = requests.get(endpoint, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            documents = data.get("documents", [])
            
            # Update last sync file if requested and we have documents
            if self.last_sync_file and documents:
                try:
                    # Find latest updated_at
                    latest_timestamp = max(doc["metadata"]["updated_at"] for doc in documents)
                    with open(self.last_sync_file, "w") as f:
                        f.write(latest_timestamp)
                except Exception as e:
                    print(f"Warning: Could not update last_sync_file: {e}")

            return [doc["content"] for doc in documents]
        except Exception as e:
            raise RuntimeError(f"Failed to fetch from OpenNotebook: {e}")
