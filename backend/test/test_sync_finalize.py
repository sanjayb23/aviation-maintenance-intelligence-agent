import asyncio

from app.models.sync import BlockMapping
from app.services.sync_coordinator import SyncCoordinator


class FakeSuperDocsService:
    def __init__(self):
        self.approve_calls = []

    async def approve(
        self,
        session_id,
        job_id,
        approved,
        changes=None,
    ):
        self.approve_calls.append(
            {
                "session_id": session_id,
                "job_id": job_id,
                "approved": approved,
                "changes": changes,
            }
        )

        return {
            "status": (
                "approved"
                if approved
                else "rejected"
            ),
            "job_id": job_id,
        }


class FakeSyncEngine:
    def __init__(self):
        self.mark_synced_calls = []

    def mark_synced(
        self,
        mapping,
        content,
    ):
        self.mark_synced_calls.append(
            {
                "mapping": mapping,
                "content": content,
            }
        )

        mapping.last_synced_content = content

        return mapping


def make_mapping():
    return BlockMapping(
        notion_block_id="notion-final-test",
        superdocs_block_id="superdocs-final-test",
        last_synced_content=(
            "Inspection every 750 hours"
        ),
    )


def test_finalize_superdocs_approved():
    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    coordinator.superdocs = (
        FakeSuperDocsService()
    )

    coordinator.engine = FakeSyncEngine()

    mapping = make_mapping()

    result = asyncio.run(
        coordinator.finalize_superdocs_sync(
            mapping=mapping,
            session_id="session-final",
            job_id="job-final",
            approved=True,
            synced_content=(
                "Inspection every 800 hours"
            ),
        )
    )

    assert result["status"] == "approved"

    assert result["mapping_updated"] is True

    assert (
        result["last_synced_content"]
        == "Inspection every 800 hours"
    )

    assert (
        mapping.last_synced_content
        == "Inspection every 800 hours"
    )

    assert (
        len(
            coordinator.superdocs.approve_calls
        )
        == 1
    )

    assert (
        coordinator.superdocs.approve_calls[0][
            "approved"
        ]
        is True
    )

    assert (
        len(
            coordinator.engine.mark_synced_calls
        )
        == 1
    )


def test_finalize_superdocs_rejected_does_not_update_mapping():
    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    coordinator.superdocs = (
        FakeSuperDocsService()
    )

    coordinator.engine = FakeSyncEngine()

    mapping = make_mapping()

    original_content = (
        mapping.last_synced_content
    )

    result = asyncio.run(
        coordinator.finalize_superdocs_sync(
            mapping=mapping,
            session_id="session-final",
            job_id="job-final",
            approved=False,
            synced_content=(
                "Inspection every 800 hours"
            ),
        )
    )

    assert result["status"] == "rejected"

    assert result["mapping_updated"] is False

    assert (
        mapping.last_synced_content
        == original_content
    )

    assert (
        len(
            coordinator.engine.mark_synced_calls
        )
        == 0
    )


def test_finalize_superdocs_passes_changes():
    coordinator = SyncCoordinator.__new__(
        SyncCoordinator
    )

    coordinator.superdocs = (
        FakeSuperDocsService()
    )

    coordinator.engine = FakeSyncEngine()

    mapping = make_mapping()

    changes = [
        {
            "block_id": "superdocs-final-test",
            "content": (
                "Inspection every 800 hours"
            ),
        }
    ]

    asyncio.run(
        coordinator.finalize_superdocs_sync(
            mapping=mapping,
            session_id="session-final",
            job_id="job-final",
            approved=True,
            synced_content=(
                "Inspection every 800 hours"
            ),
            changes=changes,
        )
    )

    assert (
        coordinator.superdocs.approve_calls[0][
            "changes"
        ]
        == changes
    )