import asyncio

import pytest

from app.services.notion_service import NotionService
from app.services.superdocs_service import SuperDocsService


class FakeResponse:
    def __init__(
        self,
        json_data=None,
        content=b"",
        status_error=None,
    ):
        self._json_data = json_data or {}
        self.content = content
        self.status_error = status_error

    def raise_for_status(self):
        if self.status_error:
            raise self.status_error

    def json(self):
        return self._json_data


class FakeAsyncClient:
    response = FakeResponse()
    calls = []

    def __init__(self, *args, **kwargs):
        self.args = args
        self.kwargs = kwargs

    async def __aenter__(self):
        return self

    async def __aexit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ):
        return False

    async def get(
        self,
        url,
        headers=None,
        params=None,
    ):
        self.calls.append(
            {
                "method": "GET",
                "url": url,
                "headers": headers,
                "params": params,
            }
        )
        return self.response

    async def post(
        self,
        url,
        headers=None,
        json=None,
    ):
        self.calls.append(
            {
                "method": "POST",
                "url": url,
                "headers": headers,
                "json": json,
            }
        )
        return self.response

    async def patch(
        self,
        url,
        headers=None,
        json=None,
    ):
        self.calls.append(
            {
                "method": "PATCH",
                "url": url,
                "headers": headers,
                "json": json,
            }
        )
        return self.response


def reset_fake_client():
    FakeAsyncClient.calls = []
    FakeAsyncClient.response = FakeResponse()


def test_notion_service_requires_api_key(monkeypatch):
    monkeypatch.delenv(
        "NOTION_API_KEY",
        raising=False,
    )

    with pytest.raises(
        RuntimeError,
        match="NOTION_API_KEY is not configured",
    ):
        NotionService()


def test_notion_headers(monkeypatch):
    monkeypatch.setenv(
        "NOTION_API_KEY",
        "test-notion-key",
    )

    service = NotionService()

    headers = service._headers()

    assert (
        headers["Authorization"]
        == "Bearer test-notion-key"
    )

    assert (
        headers["Notion-Version"]
        == "2022-06-28"
    )

    assert (
        headers["Content-Type"]
        == "application/json"
    )


def test_notion_get_page_blocks(monkeypatch):
    monkeypatch.setenv(
        "NOTION_API_KEY",
        "test-notion-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse(
        {
            "results": [
                {
                    "id": "notion-block-1",
                    "type": "paragraph",
                }
            ]
        }
    )

    monkeypatch.setattr(
        "app.services.notion_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = NotionService()

    result = asyncio.run(
        service.get_page_blocks(
            "notion-page-1"
        )
    )

    assert len(result) == 1
    assert (
        result[0]["id"]
        == "notion-block-1"
    )

    assert len(FakeAsyncClient.calls) == 1

    call = FakeAsyncClient.calls[0]

    assert call["method"] == "GET"

    assert (
        call["url"]
        == (
            "https://api.notion.com/v1/"
            "blocks/notion-page-1/children"
        )
    )

    assert (
        call["headers"]["Authorization"]
        == "Bearer test-notion-key"
    )


def test_notion_get_page_blocks_empty_results(
    monkeypatch,
):
    monkeypatch.setenv(
        "NOTION_API_KEY",
        "test-notion-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse({})

    monkeypatch.setattr(
        "app.services.notion_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = NotionService()

    result = asyncio.run(
        service.get_page_blocks(
            "notion-page-empty"
        )
    )

    assert result == []


def test_notion_append_blocks(monkeypatch):
    monkeypatch.setenv(
        "NOTION_API_KEY",
        "test-notion-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse(
        {
            "success": True,
        }
    )

    monkeypatch.setattr(
        "app.services.notion_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = NotionService()

    blocks = [
        {
            "object": "block",
            "type": "paragraph",
        }
    ]

    result = asyncio.run(
        service.append_blocks(
            "notion-page-1",
            blocks,
        )
    )

    assert result["success"] is True

    call = FakeAsyncClient.calls[0]

    assert call["method"] == "PATCH"

    assert (
        call["url"]
        == (
            "https://api.notion.com/v1/"
            "blocks/notion-page-1/children"
        )
    )

    assert call["json"] == {
        "children": blocks,
    }


def test_notion_update_block(monkeypatch):
    monkeypatch.setenv(
        "NOTION_API_KEY",
        "test-notion-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse(
        {
            "id": "notion-block-1",
            "object": "block",
        }
    )

    monkeypatch.setattr(
        "app.services.notion_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = NotionService()

    result = asyncio.run(
        service.update_block(
            "notion-block-1",
            "Inspection every 800 hours",
        )
    )

    assert (
        result["id"]
        == "notion-block-1"
    )

    call = FakeAsyncClient.calls[0]

    assert call["method"] == "PATCH"

    assert (
        call["url"]
        == (
            "https://api.notion.com/v1/"
            "blocks/notion-block-1"
        )
    )

    assert (
        call["json"]["paragraph"]["rich_text"][0][
            "text"
        ]["content"]
        == "Inspection every 800 hours"
    )


def test_superdocs_service_requires_api_key(
    monkeypatch,
):
    monkeypatch.delenv(
        "SUPERDOCS_API_KEY",
        raising=False,
    )

    with pytest.raises(
        RuntimeError,
        match="SUPERDOCS_API_KEY is not configured",
    ):
        SuperDocsService()


def test_superdocs_headers(monkeypatch):
    monkeypatch.setenv(
        "SUPERDOCS_API_KEY",
        "test-superdocs-key",
    )

    service = SuperDocsService()

    headers = service._headers()

    assert (
        headers["Authorization"]
        == "Bearer test-superdocs-key"
    )

    assert (
        headers["Content-Type"]
        == "application/json"
    )


def test_superdocs_chat(monkeypatch):
    monkeypatch.setenv(
        "SUPERDOCS_API_KEY",
        "test-superdocs-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse(
        {
            "job_id": "job-1",
            "status": "pending",
        }
    )

    monkeypatch.setattr(
        "app.services.superdocs_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = SuperDocsService()

    result = asyncio.run(
        service.chat(
            session_id="session-1",
            message="Update the document",
            document_html="<p>Test</p>",
        )
    )

    assert result["job_id"] == "job-1"

    call = FakeAsyncClient.calls[0]

    assert call["method"] == "POST"

    assert (
        call["url"]
        == "https://api.superdocs.app/v1/chat"
    )

    assert call["json"] == {
        "session_id": "session-1",
        "message": "Update the document",
        "document_html": "<p>Test</p>",
        "approval_mode": "ask_every_time",
    }


def test_superdocs_approve(monkeypatch):
    monkeypatch.setenv(
        "SUPERDOCS_API_KEY",
        "test-superdocs-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse(
        {
            "approved": True,
        }
    )

    monkeypatch.setattr(
        "app.services.superdocs_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = SuperDocsService()

    changes = [
        {
            "block_id": "block-1",
            "content": "Updated content",
        }
    ]

    result = asyncio.run(
        service.approve(
            session_id="session-1",
            job_id="job-1",
            approved=True,
            changes=changes,
        )
    )

    assert result["approved"] is True

    call = FakeAsyncClient.calls[0]

    assert call["method"] == "POST"

    assert (
        call["url"]
        == (
            "https://api.superdocs.app/v1/chat/"
            "session-1/approve"
        )
    )

    assert call["json"] == {
        "job_id": "job-1",
        "approved": True,
        "changes": changes,
    }


def test_superdocs_export_docx(monkeypatch):
    monkeypatch.setenv(
        "SUPERDOCS_API_KEY",
        "test-superdocs-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse(
        content=b"fake-docx-content"
    )

    monkeypatch.setattr(
        "app.services.superdocs_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = SuperDocsService()

    result = asyncio.run(
        service.export_docx(
            "<p>Inspection</p>",
            "inspection.docx",
        )
    )

    assert result == b"fake-docx-content"

    call = FakeAsyncClient.calls[0]

    assert call["method"] == "POST"

    assert (
        call["url"]
        == (
            "https://api.superdocs.app/v1/"
            "documents/export"
        )
    )

    assert call["json"] == {
        "html": "<p>Inspection</p>",
        "format": "docx",
        "filename": "inspection.docx",
    }


def test_superdocs_get_document(monkeypatch):
    monkeypatch.setenv(
        "SUPERDOCS_API_KEY",
        "test-superdocs-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse(
        {
            "document_id": "doc-1",
            "title": "Maintenance Document",
            "html": "<p>Inspection</p>",
        }
    )

    monkeypatch.setattr(
        "app.services.superdocs_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = SuperDocsService()

    result = asyncio.run(
        service.get_document(
            "doc-1",
            include_html=True,
        )
    )

    assert (
        result["document_id"]
        == "doc-1"
    )

    assert (
        result["title"]
        == "Maintenance Document"
    )

    call = FakeAsyncClient.calls[0]

    assert call["method"] == "GET"

    assert (
        call["url"]
        == (
            "https://api.superdocs.app/v1/"
            "documents/doc-1"
        )
    )

    assert call["params"] == {
        "include_html": "true",
    }


def test_superdocs_get_document_without_html(
    monkeypatch,
):
    monkeypatch.setenv(
        "SUPERDOCS_API_KEY",
        "test-superdocs-key",
    )

    reset_fake_client()

    FakeAsyncClient.response = FakeResponse(
        {
            "document_id": "doc-1",
        }
    )

    monkeypatch.setattr(
        "app.services.superdocs_service.httpx.AsyncClient",
        FakeAsyncClient,
    )

    service = SuperDocsService()

    result = asyncio.run(
        service.get_document(
            "doc-1",
            include_html=False,
        )
    )

    assert (
        result["document_id"]
        == "doc-1"
    )

    call = FakeAsyncClient.calls[0]

    assert call["params"] == {
        "include_html": "false",
    }