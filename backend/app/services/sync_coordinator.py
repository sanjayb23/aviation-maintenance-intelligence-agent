from app.models.sync import BlockMapping
from app.services.notion_service import NotionService
from app.services.superdocs_service import SuperDocsService
from app.services.sync_service import SyncEngine


class SyncCoordinator:
    """
    Coordinates synchronization between Notion and SuperDocs.

    SyncEngine decides what should happen.
    This class handles external API operations.
    """

    def __init__(
        self,
        notion_service: NotionService | None = None,
        superdocs_service: SuperDocsService | None = None,
    ):
        self.notion = notion_service or NotionService()
        self.superdocs = (
            superdocs_service or SuperDocsService()
        )
        self.engine = SyncEngine()

    async def preview_block_sync(
        self,
        mapping: BlockMapping,
        notion_content: str,
        superdocs_content: str,
    ) -> dict:
        """
        Determine what synchronization action is required.

        No external document is modified.
        """

        return self.engine.sync_block(
            mapping,
            notion_content,
            superdocs_content,
        )

    async def apply_notion_update(
        self,
        mapping: BlockMapping,
        content: str,
    ) -> dict:
        """
        Apply a SuperDocs change to the mapped
        Notion block.
        """

        result = await self.notion.update_block(
            mapping.notion_block_id,
            content,
        )

        return {
            "action": "to_notion",
            "status": "applied",
            "notion_block_id": mapping.notion_block_id,
            "content": content,
            "result": result,
        }

    async def propose_superdocs_update(
        self,
        session_id: str,
        document_html: str,
        content_before: str,
        content_after: str,
    ) -> dict:
        """
        Ask SuperDocs to propose a change.

        The change is NOT automatically approved.
        """

        if not session_id:
            raise ValueError(
                "session_id is required for SuperDocs update."
            )

        message = (
            "Update only the mapped block whose "
            f"current text is '{content_before}' "
            f"to exactly '{content_after}'. "
            "Do not modify any other content."
        )

        result = await self.superdocs.chat(
            session_id=session_id,
            message=message,
            document_html=document_html,
            approval_mode="ask_every_time",
        )

        returned_session_id = result.get("session_id")

        if returned_session_id is None:
            session = result.get("session")

            if isinstance(session, dict):
                returned_session_id = (
                    session.get("session_id")
                    or session.get("id")
                )

        final_session_id = (
            returned_session_id
            or session_id
        )

        job_id = result.get("job_id")

        if job_id is None:
            job = result.get("job")

            if isinstance(job, dict):
                job_id = (
                    job.get("job_id")
                    or job.get("id")
                )

        if job_id is None:
            approval = result.get("approval")

            if isinstance(approval, dict):
                job_id = (
                    approval.get("job_id")
                    or approval.get("id")
                )

        print()
        print("=" * 60)
        print("SUPERDOCS CHAT RESULT")
        print("=" * 60)
        print("ORIGINAL SESSION ID:", session_id)
        print("RETURNED SESSION ID:", returned_session_id)
        print("FINAL SESSION ID:", final_session_id)
        print("JOB ID:", job_id)
        print("FULL RESULT:", result)
        print("=" * 60)
        print()

        if not job_id:
            raise ValueError(
                "SuperDocs did not return a job_id "
                "for the pending approval."
            )

        return {
            "action": "to_superdocs",
            "status": "pending_approval",
            "job_id": job_id,
            "session_id": final_session_id,
            "result": result,
        }

    async def approve_superdocs_update(
        self,
        session_id: str,
        job_id: str,
        approved: bool,
        changes: list[dict] | None = None,
    ) -> dict:
        """
        Approve or reject a pending SuperDocs job.
        """

        if not session_id:
            raise ValueError(
                "SuperDocs session_id is required for approval."
            )

        if not job_id:
            raise ValueError(
                "SuperDocs job_id is required for approval."
            )

        print()
        print("=" * 60)
        print("SUPERDOCS APPROVAL")
        print("=" * 60)
        print("SESSION ID:", session_id)
        print("JOB ID:", job_id)
        print("APPROVED:", approved)
        print("CHANGES:", changes)
        print("=" * 60)
        print()

        result = await self.superdocs.approve(
            session_id=session_id,
            job_id=job_id,
            approved=approved,
            changes=changes,
        )

        print()
        print("SUPERDOCS APPROVAL RESPONSE:")
        print(result)
        print()

        return {
            "action": "to_superdocs",
            "status": (
                "approved"
                if approved
                else "rejected"
            ),
            "job_id": job_id,
            "session_id": session_id,
            "result": result,
        }

    async def execute_action(
        self,
        mapping: BlockMapping,
        action: str,
        content: str,
        session_id: str | None = None,
        document_html: str | None = None,
        current_superdocs_content: str | None = None,
    ) -> dict:
        """
        Execute a previously determined action.

        Notion updates can be applied directly.

        SuperDocs updates go through the approval workflow.

        Conflicts cannot be executed automatically.
        """

        if action == "to_notion":
            return await self.apply_notion_update(
                mapping=mapping,
                content=content,
            )

        if action == "to_superdocs":
            if not session_id:
                raise ValueError(
                    "session_id is required for "
                    "SuperDocs updates."
                )

            if document_html is None:
                raise ValueError(
                    "document_html is required for "
                    "SuperDocs updates."
                )

            return await self.propose_superdocs_update(
                session_id=session_id,
                document_html=document_html,
                content_before=(
                    current_superdocs_content or ""
                ),
                content_after=content,
            )

        if action == "none":
            return {
                "action": "none",
                "status": "no_change",
            }

        if action == "conflict":
            raise ValueError(
                "Conflicts must be resolved "
                "before execution."
            )

        raise ValueError(
            f"Invalid synchronization action: {action}"
        )

    async def finalize_superdocs_sync(
        self,
        mapping: BlockMapping,
        session_id: str,
        job_id: str,
        approved: bool,
        synced_content: str,
        changes: list[dict] | None = None,
    ) -> dict:
        """
        Approve/reject a pending SuperDocs change.

        Mapping state is updated only after approval.
        """

        result = await self.approve_superdocs_update(
            session_id=session_id,
            job_id=job_id,
            approved=approved,
            changes=changes,
        )

        if not approved:
            return {
                **result,
                "mapping_updated": False,
            }

        self.engine.mark_synced(
            mapping,
            synced_content,
        )

        return {
            **result,
            "mapping_updated": True,
            "last_synced_content": synced_content,
        }