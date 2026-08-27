from fastapi.testclient import TestClient

from app.main import app
from app.api import sync_routes
from app.models.sync import BlockMapping


client = TestClient(app)


def make_mapping():
    return {
        "notion_block_id": "notion-test-1",
        "superdocs_block_id": "superdocs-test-1",
        "last_synced_content": "Inspection every 750 hours",
    }


def test_preview_sync_api(monkeypatch):
    class FakeNotionService:
        async def get_page_blocks(self, page_id):
            return [
                {
                    "id": "notion-test-1",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [
                            {
                                "type": "text",
                                "plain_text": (
                                    "Inspection every 750 hours"
                                ),
                            }
                        ]
                    },
                }
            ]

    class FakeSuperDocsService:
        async def get_document(
            self,
            document_id,
            include_html=False,
        ):
            return {
                "document_id": document_id,
                "html": (
                    '<p data-chunk-id="superdocs-test-1">'
                    "Inspection every 750 hours"
                    "</p>"
                ),
            }

    class FakeMapper:
        def superdocs_html_to_blocks(self, html):
            return [
                {
                    "id": "superdocs-test-1",
                    "content": "Inspection every 750 hours",
                }
            ]

    class FakeEngine:
        def __init__(self):
            self.mapper = FakeMapper()

        def detect_block_conflicts(
            self,
            mappings,
            notion_blocks,
            superdocs_blocks,
        ):
            return []

    monkeypatch.setattr(
        sync_routes,
        "NotionService",
        FakeNotionService,
    )

    monkeypatch.setattr(
        sync_routes,
        "SuperDocsService",
        FakeSuperDocsService,
    )

    monkeypatch.setattr(
        sync_routes,
        "SyncEngine",
        FakeEngine,
    )

    response = client.post(
        "/sync/preview",
        params={
            "page_id": "notion-page-test",
            "superdocs_document_id": "superdocs-doc-test",
        },
        json=[make_mapping()],
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "preview"
    assert data["page_id"] == "notion-page-test"
    assert (
        data["superdocs_document_id"]
        == "superdocs-doc-test"
    )
    assert data["notion_blocks"] == 1
    assert data["superdocs_blocks"] == 1
    assert data["conflicts"] == []


def test_execute_sync_api(monkeypatch):
    class FakeEngine:
        def sync_block(
            self,
            mapping,
            notion_content,
            superdocs_content,
        ):
            return {
                "action": "to_superdocs",
                "content": notion_content,
            }

    monkeypatch.setattr(
        sync_routes,
        "SyncEngine",
        FakeEngine,
    )

    response = client.post(
        "/sync/execute",
        params={
            "notion_content": "Inspection every 800 hours",
            "superdocs_content": "Inspection every 750 hours",
        },
        json=make_mapping(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ready"
    assert data["action"] == "to_superdocs"
    assert (
        data["content"]
        == "Inspection every 800 hours"
    )


def test_execute_sync_conflict_api(monkeypatch):
    class FakeConflict:
        def model_dump(self):
            return {
                "block_id": "notion-test-1",
                "notion_content": "Inspection every 800 hours",
                "superdocs_content": "Inspection every 900 hours",
                "base_content": "Inspection every 750 hours",
                "resolution": None,
            }

    class FakeEngine:
        def sync_block(
            self,
            mapping,
            notion_content,
            superdocs_content,
        ):
            return {
                "action": "conflict",
                "conflict": FakeConflict(),
            }

    monkeypatch.setattr(
        sync_routes,
        "SyncEngine",
        FakeEngine,
    )

    response = client.post(
        "/sync/execute",
        params={
            "notion_content": "Inspection every 800 hours",
            "superdocs_content": "Inspection every 900 hours",
        },
        json=make_mapping(),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "conflict"
    assert data["conflict"]["block_id"] == "notion-test-1"


def test_resolve_sync_conflict_notion():
    conflict = {
        "block_id": "notion-test-1",
        "notion_content": "Inspection every 800 hours",
        "superdocs_content": "Inspection every 900 hours",
        "base_content": "Inspection every 750 hours",
        "resolution": None,
    }

    response = client.post(
        "/sync/resolve",
        json={
            "conflict": conflict,
            "request": {
                "resolution": "notion",
            },
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "resolved"
    assert data["resolution"] == "notion"
    assert (
        data["content"]
        == "Inspection every 800 hours"
    )


def test_resolve_sync_conflict_manual_requires_content():
    conflict = {
        "block_id": "notion-test-1",
        "notion_content": "Inspection every 800 hours",
        "superdocs_content": "Inspection every 900 hours",
        "base_content": "Inspection every 750 hours",
        "resolution": None,
    }

    response = client.post(
        "/sync/resolve",
        json={
            "conflict": conflict,
            "request": {
                "resolution": "manual",
            },
        },
    )

    assert response.status_code == 400


def test_resolve_sync_conflict_invalid_resolution():
    conflict = {
        "block_id": "notion-test-1",
        "notion_content": "Inspection every 800 hours",
        "superdocs_content": "Inspection every 900 hours",
        "base_content": "Inspection every 750 hours",
        "resolution": None,
    }

    response = client.post(
        "/sync/resolve",
        json={
            "conflict": conflict,
            "request": {
                "resolution": "invalid",
            },
        },
    )

    assert response.status_code == 400


def test_finalize_superdocs_route_validation():
    response = client.post(
        "/sync/finalize-superdocs",
        json={},
    )

    assert response.status_code == 422