"""Research tools MCP server — arXiv, Semantic Scholar, OpenAlex."""

from __future__ import annotations

import json
from datetime import datetime

import arxiv
import httpx
from pyalex import Works
from semanticscholar import SemanticScholar

from claude_agent_sdk import tool, create_sdk_mcp_server

from egeria.config import config
from egeria.models.paper import Paper
from egeria.store.db import Database


def _get_db() -> Database:
    return Database(config.db_path)


@tool(
    "search_arxiv",
    "Search arXiv for papers matching a query. Returns structured paper data.",
    {
        "query": str,
        "max_results": int,
    },
)
async def search_arxiv(args: dict) -> dict:
    query = args["query"]
    max_results = args.get("max_results", 10)

    client = arxiv.Client()
    search = arxiv.Search(
        query=query,
        max_results=max_results,
        sort_by=arxiv.SortCriterion.Relevance,
    )

    papers = []
    db = _get_db()
    try:
        for result in client.results(search):
            paper = Paper(
                id=f"arxiv:{result.entry_id.split('/')[-1]}",
                title=result.title,
                authors=[a.name for a in result.authors],
                abstract=result.summary,
                url=result.entry_id,
                source="arxiv",
                external_id=result.entry_id.split("/")[-1],
                published_date=result.published,
                categories=result.categories,
            )
            db.upsert_paper(paper)
            papers.append(paper.model_dump(mode="json"))
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps({"papers": papers, "count": len(papers)}, default=str),
            }
        ]
    }


@tool(
    "search_semantic_scholar",
    "Search Semantic Scholar for papers. Good for citation-rich results.",
    {
        "query": str,
        "max_results": int,
    },
)
async def search_semantic_scholar(args: dict) -> dict:
    query = args["query"]
    max_results = args.get("max_results", 10)

    api_key = config.semantic_scholar_api_key or None
    sch = SemanticScholar(api_key=api_key)

    results = sch.search_paper(
        query,
        limit=max_results,
        fields=["title", "abstract", "authors", "url", "year", "citationCount", "fieldsOfStudy", "externalIds"],
    )

    papers = []
    db = _get_db()
    try:
        for r in results[:max_results]:
            ext_id = r.get("paperId", "")
            paper = Paper(
                id=f"semantic_scholar:{ext_id}",
                title=r.get("title", ""),
                authors=[a.get("name", "") for a in (r.get("authors") or [])],
                abstract=r.get("abstract") or "",
                url=r.get("url") or f"https://www.semanticscholar.org/paper/{ext_id}",
                source="semantic_scholar",
                external_id=ext_id,
                published_date=datetime(r["year"], 1, 1) if r.get("year") else None,
                categories=r.get("fieldsOfStudy") or [],
                citation_count=r.get("citationCount") or 0,
            )
            db.upsert_paper(paper)
            papers.append(paper.model_dump(mode="json"))
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps({"papers": papers, "count": len(papers)}, default=str),
            }
        ]
    }


@tool(
    "search_openalex",
    "Search OpenAlex for open-access research papers.",
    {
        "query": str,
        "max_results": int,
    },
)
async def search_openalex(args: dict) -> dict:
    query = args["query"]
    max_results = args.get("max_results", 10)

    works = Works().search(query).get(per_page=max_results)

    papers = []
    db = _get_db()
    try:
        for w in works:
            ext_id = w.get("id", "").split("/")[-1]
            authorships = w.get("authorships") or []
            paper = Paper(
                id=f"openalex:{ext_id}",
                title=w.get("title") or "",
                authors=[
                    (a.get("author") or {}).get("display_name", "")
                    for a in authorships
                ],
                abstract=w.get("abstract") or "",
                url=w.get("doi") or w.get("id", ""),
                source="openalex",
                external_id=ext_id,
                published_date=w.get("publication_date"),
                categories=[
                    (c.get("concept") or c).get("display_name", "")
                    for c in (w.get("concepts") or [])[:5]
                ],
                citation_count=w.get("cited_by_count") or 0,
            )
            db.upsert_paper(paper)
            papers.append(paper.model_dump(mode="json"))
    finally:
        db.close()

    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps({"papers": papers, "count": len(papers)}, default=str),
            }
        ]
    }


@tool(
    "get_stored_papers",
    "Retrieve papers from the local database, optionally filtered by source.",
    {
        "source": str,
        "limit": int,
    },
)
async def get_stored_papers(args: dict) -> dict:
    source = args.get("source")
    limit = args.get("limit", 50)
    db = _get_db()
    try:
        papers = db.get_papers(limit=limit, source=source if source else None)
    finally:
        db.close()
    return {
        "content": [
            {
                "type": "text",
                "text": json.dumps(
                    {"papers": [p.model_dump(mode="json") for p in papers], "count": len(papers)},
                    default=str,
                ),
            }
        ]
    }


research_tools_server = create_sdk_mcp_server(
    "research-tools",
    tools=[search_arxiv, search_semantic_scholar, search_openalex, get_stored_papers],
)
