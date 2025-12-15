from mcp_app import mcp

from services.index_service import NotesIndexService

@mcp.tool
def semantic_search_notes(query: str, top_k: int = 5):
    """
    Perform semantic search on notes using Qdrant.
    Args:
        query (str): The search query.
        top_k (int): Number of top results to return default is 5.
    
    """
    index_service = NotesIndexService()
    results = index_service.search(
        query=query,
        top_k=top_k
    )
    return {
        "query": query,
        "top_k": top_k,
        "results": results
    }