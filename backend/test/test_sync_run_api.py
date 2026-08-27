from fastapi.testclient import TestClient

from app.main import app
from app.api import sync_routes


client = TestClient(app)


def test_sync_run_no_changes(monkeypatch):
    class FakeNotionService:
        async def get_page_blocks(self, page_id):
            return [
                {
                    "id": "notion-run-1",
                    "type": "paragraph",
                    "paragraph": {
                        "rich_text": [
                            {
                                "type": "text",
                                "plain_text": (
                                    "Inspection every 750 hours"
                                ),
                            }
                        ],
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
                    '<p data-chunk-id="superdocs-run-1">'
                    "Inspection every 750 hours"
                    "</p>"
                ),
            }

    class FakeMapper:
        def superdocs_html_to_blocks(self, html):
            return [
                {
                    "id": "superdocs-run-1",
                    "content": (
                        "Inspection every 750 hours"
                    ),
                }
            ]

    class FakeEngine:
        def __init__(self):
            self.mapper = FakeMapper()

        def load_mappings(self):
            return [
                type(
                    "Mapping",
                    (),
                    {
                        "mapping_id": "mapping-run-1",
                        "notion_block_id": "notion-run-1",
                        "superdocs_block_id": (
                            "superdocs-run-1"
                        ),
                        "last_synced_content": (
                            "Inspection every 750 hours"
                        ),
                    },
                )()
            ]

        def build_sync_plan(
            self,
            mappings,
            notion_blocks,
            superdocs_blocks,
        ):
            return [
                {
                    "mapping_id": "mapping-run-1",
                    "action": "none",
                    "content": (
                        "Inspection every 750 hours"
                    ),
                }
            ]

        def mark_synced(
            self,
            mapping,
            content,
        ):
            mapping.last_synced_content = content

    class FakeCoordinator:
        def __init__(
            self,
            notion_service,
            superdocs_service,
        ):
            pass

        async def execute_action(
            self,
            mapping,
            action,
            content,
            **kwargs,
        ):
            return {
                "status": "completed",
                "action": action,
                "content": content,
            }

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

    monkeypatch.setattr(
        sync_routes,
        "SyncCoordinator",
        FakeCoordinator,
    )

    response = client.post(
        "/sync/run",
        params={
            "page_id": "notion-page-run",
            "superdocs_document_id": (
                "superdocs-doc-run"
            ),
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "completed"
    assert data["page_id"] == "notion-page-run"
    assert (
        data["superdocs_document_id"]
        == "superdocs-doc-run"
    )
    assert data["notion_blocks"] == 1
    assert data["superdocs_blocks"] == 1
    assert data["mappings"] == 1
    assert len(data["results"]) == 1
    assert data["results"][0]["action"] == "none"
    assert (
        data["results"][0]["status"]
        == "no_change"
    )


def test_sync_run_requires_page_id():
    response = client.post(
        "/sync/run",
        params={
            "superdocs_document_id": (
                "superdocs-doc-run"
            ),
        },
    )

    assert response.status_code == 422


def test_sync_run_requires_superdocs_document_id():
    response = client.post(
        "/sync/run",
        params={
            "page_id": "notion-page-run",
        },
    )

    assert response.status_code == 422


def test_sync_run_missing_parameters():
    response = client.post(
        "/sync/run"
    )

    assert response.status_code == 422