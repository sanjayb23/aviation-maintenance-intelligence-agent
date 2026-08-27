import asyncio

from app.models.sync import BlockMapping
from app.services.sync_coordinator import SyncCoordinator


def make_mapping():
    return BlockMapping(
        notion_block_id="notion-coordinator-test",
        superdocs_block_id="superdocs-coordinator-test",
        last_synced_content="Inspection every 750 hours",
    )


class FakeNotionService:
    def __init__(self):
        self.calls = []

    async def update_block(self, block_id, content):
        self.calls.append(
            {
                "block_id": block_id,
                "content": content,
            }
        )

        return {
            "id": block_id,
            "content": content,
        }


class FakeSuperDocsService:
    def __init__(self):
        self.chat_calls = []
        self.approve_calls = []

    async def chat(
        self,
        session_id,
        message,
        document_html,
        approval_mode,
    ):
        self.chat_calls.append(
            {
                "session_id": session_id,
                "message": message,
                "document_html": document_html,
                "approval_mode": approval_mode,
            }
        )

        return {
            "job_id": "job-coordinator-test",
            "status": "pending",
        }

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
            "job_id": job_id,
            "approved": approved,
        }


def test_preview_block_sync():
    async def run():
        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=FakeSuperDocsService(),
        )

        mapping = make_mapping()

        result = await coordinator.preview_block_sync(
            mapping,
            "Inspection every 800 hours",
            "Inspection every 750 hours",
        )

        assert result["action"] == "to_superdocs"
        assert (
            result["content"]
            == "Inspection every 800 hours"
        )

    asyncio.run(run())


def test_apply_notion_update():
    async def run():
        notion = FakeNotionService()

        coordinator = SyncCoordinator(
            notion_service=notion,
            superdocs_service=FakeSuperDocsService(),
        )

        mapping = make_mapping()

        result = await coordinator.apply_notion_update(
            mapping,
            "Inspection every 800 hours",
        )

        assert result["action"] == "to_notion"
        assert result["status"] == "applied"
        assert (
            result["notion_block_id"]
            == "notion-coordinator-test"
        )
        assert (
            result["content"]
            == "Inspection every 800 hours"
        )

        assert len(notion.calls) == 1

        assert (
            notion.calls[0]["block_id"]
            == "notion-coordinator-test"
        )

        assert (
            notion.calls[0]["content"]
            == "Inspection every 800 hours"
        )

    asyncio.run(run())


def test_propose_superdocs_update():
    async def run():
        superdocs = FakeSuperDocsService()

        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=superdocs,
        )

        result = await coordinator.propose_superdocs_update(
            session_id="session-coordinator-test",
            document_html="<p>Inspection every 750 hours</p>",
            content_before="Inspection every 750 hours",
            content_after="Inspection every 800 hours",
        )

        assert result["action"] == "to_superdocs"
        assert result["status"] == "pending_approval"

        assert len(superdocs.chat_calls) == 1

        call = superdocs.chat_calls[0]

        assert (
            call["session_id"]
            == "session-coordinator-test"
        )

        assert (
            call["document_html"]
            == "<p>Inspection every 750 hours</p>"
        )

        assert (
            call["approval_mode"]
            == "ask_every_time"
        )

        assert (
            "Inspection every 750 hours"
            in call["message"]
        )

        assert (
            "Inspection every 800 hours"
            in call["message"]
        )

    asyncio.run(run())


def test_approve_superdocs_update():
    async def run():
        superdocs = FakeSuperDocsService()

        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=superdocs,
        )

        changes = [
            {
                "block_id": "superdocs-coordinator-test",
                "content": "Inspection every 800 hours",
            }
        ]

        result = await coordinator.approve_superdocs_update(
            session_id="session-coordinator-test",
            job_id="job-coordinator-test",
            approved=True,
            changes=changes,
        )

        assert result["action"] == "to_superdocs"
        assert result["status"] == "approved"

        assert len(superdocs.approve_calls) == 1

        call = superdocs.approve_calls[0]

        assert (
            call["session_id"]
            == "session-coordinator-test"
        )

        assert (
            call["job_id"]
            == "job-coordinator-test"
        )

        assert call["approved"] is True
        assert call["changes"] == changes

    asyncio.run(run())


def test_execute_action_to_notion():
    async def run():
        notion = FakeNotionService()

        coordinator = SyncCoordinator(
            notion_service=notion,
            superdocs_service=FakeSuperDocsService(),
        )

        result = await coordinator.execute_action(
            mapping=make_mapping(),
            action="to_notion",
            content="Inspection every 800 hours",
        )

        assert result["action"] == "to_notion"
        assert result["status"] == "applied"

        assert len(notion.calls) == 1

    asyncio.run(run())


def test_execute_action_to_superdocs_requires_session():
    async def run():
        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=FakeSuperDocsService(),
        )

        try:
            await coordinator.execute_action(
                mapping=make_mapping(),
                action="to_superdocs",
                content="Inspection every 800 hours",
                document_html="<p>test</p>",
            )

            assert False, "Expected ValueError"

        except ValueError as exc:
            assert (
                str(exc)
                == (
                    "session_id and document_html "
                    "are required for SuperDocs updates"
                )
            )

    asyncio.run(run())


def test_execute_action_none():
    async def run():
        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=FakeSuperDocsService(),
        )

        result = await coordinator.execute_action(
            mapping=make_mapping(),
            action="none",
            content="Inspection every 750 hours",
        )

        assert result["action"] == "none"
        assert result["status"] == "no_change"

    asyncio.run(run())


def test_execute_action_conflict_is_rejected():
    async def run():
        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=FakeSuperDocsService(),
        )

        try:
            await coordinator.execute_action(
                mapping=make_mapping(),
                action="conflict",
                content="Inspection every 800 hours",
            )

            assert False, "Expected ValueError"

        except ValueError as exc:
            assert (
                str(exc)
                == (
                    "Conflicts must be resolved "
                    "before execution."
                )
            )

    asyncio.run(run())


def test_finalize_superdocs_rejected_does_not_update_mapping():
    async def run():
        superdocs = FakeSuperDocsService()

        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=superdocs,
        )

        class FakeEngine:
            def __init__(self):
                self.mark_synced_called = False

            def mark_synced(self, mapping, content):
                self.mark_synced_called = True

        fake_engine = FakeEngine()
        coordinator.engine = fake_engine

        mapping = make_mapping()

        result = await coordinator.finalize_superdocs_sync(
            mapping=mapping,
            session_id="session-coordinator-test",
            job_id="job-coordinator-test",
            approved=False,
            synced_content="Inspection every 800 hours",
        )

        assert result["status"] == "rejected"
        assert result["mapping_updated"] is False
        assert (
            fake_engine.mark_synced_called
            is False
        )

        assert (
            mapping.last_synced_content
            == "Inspection every 750 hours"
        )

    asyncio.run(run())


def test_finalize_superdocs_approved_updates_mapping():
    async def run():
        superdocs = FakeSuperDocsService()

        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=superdocs,
        )

        class FakeEngine:
            def __init__(self):
                self.calls = []

            def mark_synced(self, mapping, content):
                self.calls.append(
                    {
                        "mapping": mapping,
                        "content": content,
                    }
                )

                mapping.last_synced_content = content

                return mapping

        fake_engine = FakeEngine()
        coordinator.engine = fake_engine

        mapping = make_mapping()

        result = await coordinator.finalize_superdocs_sync(
            mapping=mapping,
            session_id="session-coordinator-test",
            job_id="job-coordinator-test",
            approved=True,
            synced_content="Inspection every 800 hours",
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

        assert len(fake_engine.calls) == 1

        assert (
            fake_engine.calls[0]["content"]
            == "Inspection every 800 hours"
        )


def test_execute_action_invalid_action():
    async def run():
        coordinator = SyncCoordinator(
            notion_service=FakeNotionService(),
            superdocs_service=FakeSuperDocsService(),
        )

        try:
            await coordinator.execute_action(
                mapping=make_mapping(),
                action="invalid",
                content="test",
            )

            assert False, "Expected ValueError"

        except ValueError as exc:
            assert (
                str(exc)
                == "Invalid synchronization action: invalid"
            )

    asyncio.run(run())