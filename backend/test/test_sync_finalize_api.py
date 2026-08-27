import asyncio

import app.api.sync_routes as sync_routes
from app.models.sync import BlockMapping


class FakeCoordinator:
    def __init__(self):
        self.calls = []

    async def finalize_superdocs_sync(
        self,
        mapping,
        session_id,
        job_id,
        approved,
        synced_content,
        changes=None,
    ):
        self.calls.append(
            {
                "mapping": mapping,
                "session_id": session_id,
                "job_id": job_id,
                "approved": approved,
                "synced_content": synced_content,
                "changes": changes,
            }
        )

        return {
            "action": "to_superdocs",
            "status": (
                "approved"
                if approved
                else "rejected"
            ),
            "mapping_updated": approved,
            "last_synced_content": (
                synced_content
                if approved
                else mapping.last_synced_content
            ),
        }


def make_mapping():
    return BlockMapping(
        notion_block_id="notion-final-api",
        superdocs_block_id="superdocs-final-api",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )


def test_finalize_superdocs_api_approved():
    original = sync_routes.SyncCoordinator

    fake = FakeCoordinator()

    class Factory:
        def __new__(cls):
            return fake

    try:
        sync_routes.SyncCoordinator = Factory

        mapping = make_mapping()

        result = asyncio.run(
            sync_routes.finalize_superdocs_sync(
                mapping=mapping,
                session_id="session-api",
                job_id="job-api",
                approved=True,
                synced_content=(
                    "Inspection every 800 hours"
                ),
            )
        )

        assert result["status"] == "approved"

        assert (
            result["mapping_updated"]
            is True
        )

        assert (
            result["last_synced_content"]
            == "Inspection every 800 hours"
        )

        assert len(fake.calls) == 1

        call = fake.calls[0]

        assert (
            call["session_id"]
            == "session-api"
        )

        assert (
            call["job_id"]
            == "job-api"
        )

        assert call["approved"] is True

        assert (
            call["synced_content"]
            == "Inspection every 800 hours"
        )

    finally:
        sync_routes.SyncCoordinator = original


def test_finalize_superdocs_api_rejected():
    original = sync_routes.SyncCoordinator

    fake = FakeCoordinator()

    class Factory:
        def __new__(cls):
            return fake

    try:
        sync_routes.SyncCoordinator = Factory

        mapping = make_mapping()

        result = asyncio.run(
            sync_routes.finalize_superdocs_sync(
                mapping=mapping,
                session_id="session-api",
                job_id="job-api",
                approved=False,
                synced_content=(
                    "Inspection every 800 hours"
                ),
            )
        )

        assert result["status"] == "rejected"

        assert (
            result["mapping_updated"]
            is False
        )

        assert (
            result["last_synced_content"]
            == "Inspection every 750 hours"
        )

        assert len(fake.calls) == 1

        assert (
            fake.calls[0]["approved"]
            is False
        )

    finally:
        sync_routes.SyncCoordinator = original


def test_finalize_superdocs_api_passes_changes():
    original = sync_routes.SyncCoordinator

    fake = FakeCoordinator()

    class Factory:
        def __new__(cls):
            return fake

    try:
        sync_routes.SyncCoordinator = Factory

        mapping = make_mapping()

        changes = [
            {
                "block_id": "superdocs-final-api",
                "content": (
                    "Inspection every 800 hours"
                ),
            }
        ]

        result = asyncio.run(
            sync_routes.finalize_superdocs_sync(
                mapping=mapping,
                session_id="session-api",
                job_id="job-api",
                approved=True,
                synced_content=(
                    "Inspection every 800 hours"
                ),
                changes=changes,
            )
        )

        assert result["status"] == "approved"

        assert (
            fake.calls[0]["changes"]
            == changes
        )

    finally:
        sync_routes.SyncCoordinator = original