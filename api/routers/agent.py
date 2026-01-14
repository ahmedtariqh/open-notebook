from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel
from open_notebook.database.repository import repo_query, ensure_record_id
from open_notebook.domain.notebook import Notebook, Note, Source
from api.auth import check_agent_token
import logging

# Try importing markdownify, handle if missing (though we added it to pyproject.toml)
try:
    from markdownify import markdownify as md
except ImportError:
    def md(text):
        return text

logger = logging.getLogger(__name__)

router = APIRouter()


class AgentDocumentMetadata(BaseModel):
    author: str = "User" 
    updated_at: str
    created_at: str
    document_type: str # "note" or "source"
    note_type: Optional[str] = None
    title: Optional[str] = None


class AgentDocument(BaseModel):
    id: str
    content: str
    metadata: AgentDocumentMetadata


class AgentExportResponse(BaseModel):
    documents: List[AgentDocument]


@router.get("/agent/export", dependencies=[Depends(check_agent_token)], response_model=AgentExportResponse)
async def agent_export(
    since_timestamp: Optional[str] = Query(None, description="ISO timestamp to filter items updated since"),
    notebook_id: Optional[str] = Query(None, description="Filter by notebook ID"),
    tags: Optional[str] = Query(None, description="Comma-separated tags to filter (currently ignored)")
):
    try:
        documents = []
        
        # 1. Fetch Notes
        notes_query = "SELECT * FROM note"
        notes_params = {}
        
        if notebook_id:
            # Join with artifact to filter by notebook
            notes_query = "SELECT * FROM (SELECT VALUE in FROM artifact WHERE out = $notebook_id AND in.id.table = 'note' FETCH in)"
            notes_params["notebook_id"] = ensure_record_id(notebook_id)
        
        if since_timestamp:
            if notebook_id:
                notes_query = f"SELECT * FROM ({notes_query}) WHERE updated > $since_timestamp"
            else:
                notes_query += " WHERE updated > $since_timestamp"
            notes_params["since_timestamp"] = since_timestamp
            
        notes_query += " ORDER BY updated DESC"
        
        notes_data = await repo_query(notes_query, notes_params)
        # SurrealDB might return the fetched objects differently depending on the query
        if notebook_id and notes_data and "in" in notes_data[0]:
            notes = [n["in"] for n in notes_data]
        else:
            notes = notes_data

        for note in notes:
            content = note.get("content", "") or ""
            markdown_content = md(content).strip()
            title = note.get("title", "Untitled Note")
            full_content = f"# {title}\n\n{markdown_content}"
            
            doc = AgentDocument(
                id=str(note.get("id")),
                content=full_content,
                metadata=AgentDocumentMetadata(
                    updated_at=str(note.get("updated")),
                    created_at=str(note.get("created")),
                    document_type="note",
                    note_type=note.get("note_type"),
                    title=title
                )
            )
            documents.append(doc)

        # 2. Fetch Sources
        sources_query = "SELECT * FROM source"
        sources_params = {}

        if notebook_id:
            sources_query = "SELECT * FROM (SELECT VALUE in FROM reference WHERE out = $notebook_id FETCH in)"
            sources_params["notebook_id"] = ensure_record_id(notebook_id)

        if since_timestamp:
            if notebook_id:
                sources_query = f"SELECT * FROM ({sources_query}) WHERE updated > $since_timestamp"
            else:
                sources_query += " WHERE updated > $since_timestamp"
            sources_params["since_timestamp"] = since_timestamp

        sources_query += " ORDER BY updated DESC"

        sources_data = await repo_query(sources_query, sources_params)
        if notebook_id and sources_data and "in" in sources_data[0]:
            sources = [s["in"] for s in sources_data]
        else:
            sources = sources_data

        for source in sources:
            # Use full_text for sources
            content = source.get("full_text", "") or ""
            title = source.get("title", "Untitled Source")
            
            # Sources might already be markdown or plain text, but we'll run md() just in case
            # or if it contains HTML from a web link
            markdown_content = md(content).strip()
            full_content = f"# {title}\n\n{markdown_content}"

            doc = AgentDocument(
                id=str(source.get("id")),
                content=full_content,
                metadata=AgentDocumentMetadata(
                    updated_at=str(source.get("updated")),
                    created_at=str(source.get("created")),
                    document_type="source",
                    title=title
                )
            )
            documents.append(doc)
            
        return AgentExportResponse(documents=documents)
    except Exception as e:
        logger.error(f"Error exporting items for agent: {str(e)}")
        logger.exception(e)
        raise HTTPException(status_code=500, detail=f"Error exporting items: {str(e)}")
