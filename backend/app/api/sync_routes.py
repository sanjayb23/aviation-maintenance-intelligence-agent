from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.models.sync import (
    BlockMapping,
    SyncConflict,
)
from app.services.notion_service import NotionService
from app.services.superdocs_service import SuperDocsService
from app.services.sync_coordinator import SyncCoordinator
from app.services.sync_service import (
    SyncEngine,
    resolve_conflict,
)


router = APIRouter(
    prefix="/sync",
    tags=["sync"],
)


class ConflictResolutionRequest(BaseModel):
    resolution: str
    manual_content: str | None = None


@router.post("/preview")
async def preview_sync(
    page_id: str,
    superdocs_document_id: str,
    mappings: list[BlockMapping],
):
    """
    Preview synchronization between Notion and SuperDocs.

    No changes are committed.

    If no mappings are supplied by the frontend,
    initial mappings are created automatically by
    matching identical Notion and SuperDocs block content.
    """

    try:
        # ---------------------------------------------------------
        # 1. Create services
        # ---------------------------------------------------------

        notion_service = NotionService()
        superdocs_service = SuperDocsService()
        engine = SyncEngine()

        # ---------------------------------------------------------
        # 2. Fetch current Notion blocks
        # ---------------------------------------------------------

        notion_blocks = (
            await notion_service.get_page_blocks(
                page_id
            )
        )

        # ---------------------------------------------------------
        # 3. Fetch current SuperDocs document
        # ---------------------------------------------------------

        superdocs_document = (
            await superdocs_service.get_document(
                document_id=superdocs_document_id,
                include_html=True,
            )
        )

        superdocs_html = (
            superdocs_document.get("html", "")
        )

        # ---------------------------------------------------------
        # 4. Convert SuperDocs HTML into blocks
        # ---------------------------------------------------------

        superdocs_blocks = (
            engine.mapper.superdocs_html_to_blocks(
                superdocs_html
            )
        )

        # ---------------------------------------------------------
        # 5. Create initial mappings if the frontend
        #    did not provide any mappings.
        # ---------------------------------------------------------

        if not mappings:
            mappings = engine.create_mappings(
                notion_blocks=notion_blocks,
                superdocs_blocks=superdocs_blocks,
            )

        # ---------------------------------------------------------
        # 6. Detect conflicts using the mappings
        # ---------------------------------------------------------

        conflicts = engine.detect_block_conflicts(
            mappings=mappings,
            notion_blocks=notion_blocks,
            superdocs_blocks=superdocs_blocks,
        )

        # ---------------------------------------------------------
        # 7. Return preview result
        # ---------------------------------------------------------

        return {
            "status": "preview",
            "page_id": page_id,
            "superdocs_document_id": (
                superdocs_document_id
            ),
            "notion_blocks": len(
                notion_blocks
            ),
            "superdocs_blocks": len(
                superdocs_blocks
            ),
            "mappings": len(mappings),
            "conflicts": [
                conflict.model_dump()
                for conflict in conflicts
            ],
            "message": (
                "Synchronization preview completed. "
                "No changes were committed."
            ),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


@router.post("/execute")
async def execute_sync(
    mapping: BlockMapping,
    notion_content: str,
    superdocs_content: str,
):
    """
    Determine the synchronization action for one block.

    Conflicts are never automatically resolved.
    """

    try:
        engine = SyncEngine()

        result = engine.sync_block(
            mapping=mapping,
            notion_content=notion_content,
            superdocs_content=superdocs_content,
        )

        if result["action"] == "conflict":
            return {
                "status": "conflict",
                "message": (
                    "Both sides changed differently. "
                    "Human resolution is required."
                ),
                "conflict": (
                    result["conflict"].model_dump()
                    if result.get("conflict")
                    else None
                ),
            }

        if result["action"] == "none":
            return {
                "status": "no_change",
                "message": (
                    "No synchronization required."
                ),
            }

        return {
            "status": "ready",
            "action": result["action"],
            "content": result["content"],
            "message": (
                "Synchronization action determined. "
                "External changes require the "
                "appropriate approval flow."
            ),
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )

@router.post("/resolve")
async def resolve_sync_conflict(
    conflict: SyncConflict,
    request: ConflictResolutionRequest,
    superdocs_document_id: str,
):
    """
    Resolve a synchronization conflict.

    Selecting Notion creates a pending SuperDocs
    approval job. SuperDocs is NOT modified until
    the user approves that job.
    """

    resolution = request.resolution

    if resolution not in {
        "notion",
        "superdocs",
        "manual",
    }:
        raise HTTPException(
            status_code=400,
            detail=(
                "Invalid resolution. Use "
                "notion, superdocs, or manual."
            ),
        )

    # --------------------------------------------------
    # Determine the selected content
    # --------------------------------------------------

    if resolution == "manual":
        if not request.manual_content:
            raise HTTPException(
                status_code=400,
                detail=(
                    "manual_content is required "
                    "for manual resolution."
                ),
            )

        content = request.manual_content

    else:
        content = resolve_conflict(
            conflict,
            resolution,
        )

    # --------------------------------------------------
    # SuperDocs already contains the selected value.
    # Nothing needs to be sent to SuperDocs.
    # --------------------------------------------------

    if resolution == "superdocs":
        mapping_id = getattr(
            conflict,
            "mapping_id",
            None,
        )

        if not mapping_id:
            raise HTTPException(
                status_code=400,
                detail="mapping_id is required for SuperDocs resolution.",
            )

        engine = SyncEngine()
        mappings = engine.load_mappings()

        mapping = next(
            (
                item
                for item in mappings
                if item.mapping_id == mapping_id
            ),
            None,
        )

        if mapping is None:
            raise HTTPException(
                status_code=404,
                detail=f"Mapping '{mapping_id}' was not found.",
            )

        notion_service = NotionService()

        result = await notion_service.update_block(
            mapping.notion_block_id,
            content,
        )

        engine.mark_synced(
            mapping,
            content,
        )

        return {
            "status": "resolved",
            "resolution": "superdocs",
            "content": content,
            "mapping_id": mapping.mapping_id,
            "notion_block_id": mapping.notion_block_id,
            "notion_updated": True,
            "result": result,
        }

    # --------------------------------------------------
    # Notion wins.
    #
    # The selected Notion content must become a
    # pending SuperDocs change.
    # --------------------------------------------------

    mapping_id = getattr(
        conflict,
        "mapping_id",
        None,
    )

    if not mapping_id:
        raise HTTPException(
            status_code=400,
            detail=(
                "mapping_id is required to create "
                "the SuperDocs approval job."
            ),
        )

    engine = SyncEngine()

    mappings = engine.load_mappings()

    mapping = next(
        (
            item
            for item in mappings
            if item.mapping_id == mapping_id
        ),
        None,
    )

    if mapping is None:
        raise HTTPException(
            status_code=404,
            detail=(
                f"Mapping '{mapping_id}' "
                "was not found."
            ),
        )

    # --------------------------------------------------
    # Load the current SuperDocs document.
    # --------------------------------------------------

    superdocs_service = SuperDocsService()

    document = await superdocs_service.get_document(
        document_id=superdocs_document_id,
        include_html=True,
    )

    document_html = (
        document.get("html")
        or document.get("document_html")
        or ""
    )

    if not document_html:
        raise HTTPException(
            status_code=502,
            detail=(
                "SuperDocs document HTML was not "
                "returned by the API."
            ),
        )

    # --------------------------------------------------
    # Create the coordinator.
    # --------------------------------------------------

    coordinator = SyncCoordinator(
        superdocs_service=superdocs_service,
    )

    # --------------------------------------------------
    # Use the actual SuperDocs value from the conflict.
    # --------------------------------------------------

    current_superdocs_content = (
        getattr(
            conflict,
            "superdocs_content",
            None,
        )
        or ""
    )

    # --------------------------------------------------
    # Create the SuperDocs pending approval job.
    # --------------------------------------------------

    result = await coordinator.execute_action(
        mapping=mapping,
        action="to_superdocs",
        content=content,
        session_id=f"sync-{mapping.mapping_id}",
        document_html=document_html,
        current_superdocs_content=(
            current_superdocs_content
        ),
    )

    # --------------------------------------------------
    # Return the approval information to the frontend.
    # --------------------------------------------------

    return {
        "status": "pending_approval",
        "resolution": "notion",
        "content": content,
        "approval": {
            **result,
            "mapping_id": mapping.mapping_id,
            "content": content,
        },
    }

@router.post("/run")
async def run_sync(
    page_id: str,
    superdocs_document_id: str,
):
    """
    Run synchronization using persisted mappings.

    Rules:
    - No change -> do nothing.
    - Notion-only change -> update SuperDocs.
    - SuperDocs-only change -> update Notion.
    - Conflict -> human resolution required.
    """

    try:
        # ---------------------------------------------------------
        # 1. Create services
        # ---------------------------------------------------------

        notion_service = NotionService()
        superdocs_service = SuperDocsService()
        engine = SyncEngine()

        coordinator = SyncCoordinator(
            notion_service=notion_service,
            superdocs_service=superdocs_service,
        )

        # ---------------------------------------------------------
        # 2. Fetch current Notion blocks
        # ---------------------------------------------------------

        notion_blocks = (
            await notion_service.get_page_blocks(
                page_id
            )
        )

        # ---------------------------------------------------------
        # 3. Fetch current SuperDocs document
        # ---------------------------------------------------------

        superdocs_document = (
            await superdocs_service.get_document(
                document_id=superdocs_document_id,
                include_html=True,
            )
        )

        superdocs_html = (
            superdocs_document.get("html", "")
        )

        # ---------------------------------------------------------
        # 4. Convert SuperDocs HTML into blocks
        # ---------------------------------------------------------

        superdocs_blocks = (
            engine.mapper.superdocs_html_to_blocks(
                superdocs_html
            )
        )

        # ---------------------------------------------------------
        # 5. Load persisted mappings
        # ---------------------------------------------------------

        mappings = engine.load_mappings()

        # ---------------------------------------------------------
        # 6. If there are no mappings yet, create them
        # ---------------------------------------------------------

        if not mappings:
            mappings = engine.create_mappings(
                notion_blocks=notion_blocks,
                superdocs_blocks=superdocs_blocks,
            )

        # ---------------------------------------------------------
        # 7. Build synchronization plan
        # ---------------------------------------------------------

        plan = engine.build_sync_plan(
            mappings=mappings,
            notion_blocks=notion_blocks,
            superdocs_blocks=superdocs_blocks,
        )

        results = []

        # ---------------------------------------------------------
        # 8. Execute synchronization plan
        # ---------------------------------------------------------

        for item in plan:

            action = item["action"]

            # -----------------------------------------------------
            # No changes
            # -----------------------------------------------------

            if action == "none":
                results.append(
                    {
                        **item,
                        "status": "no_change",
                    }
                )
                continue

            # -----------------------------------------------------
            # Conflict
            # -----------------------------------------------------

            if action == "conflict":
                # Flatten the conflict payload so the frontend receives
                # the actual Notion/SuperDocs values directly.
                conflict_data = item.get("conflict")

                if hasattr(conflict_data, "model_dump"):
                    conflict_data = conflict_data.model_dump()

                if not isinstance(conflict_data, dict):
                    conflict_data = {}

                results.append(
                    {
                        **item,
                        "status": "conflict",
                        "message": (
                            "Human resolution required."
                        ),
                        "conflict": conflict_data,
                        "notion_content": conflict_data.get(
                            "notion_content", ""
                        ),
                        "superdocs_content": conflict_data.get(
                            "superdocs_content", ""
                        ),
                        "base_content": conflict_data.get(
                            "base_content", ""
                        ),
                    }
                )
                continue

            # -----------------------------------------------------
            # Find mapping
            # -----------------------------------------------------

            mapping = next(
                (
                    mapping
                    for mapping in mappings
                    if mapping.mapping_id
                    == item["mapping_id"]
                ),
                None,
            )

            if mapping is None:
                continue

            # -----------------------------------------------------
            # Update Notion
            # -----------------------------------------------------

            if action == "to_notion":

                result = await coordinator.execute_action(
                    mapping=mapping,
                    action=action,
                    content=item["content"],
                )

                engine.mark_synced(
                    mapping,
                    item["content"],
                )

                results.append(
                    {
                        **item,
                        **result,
                    }
                )

                continue

            # -----------------------------------------------------
            # Update SuperDocs
            # -----------------------------------------------------

            if action == "to_superdocs":
                # Get the actual current SuperDocs content
                # for this mapped block.
                current_superdocs_content = ""

                for block in superdocs_blocks:
                    if block.get("id") == mapping.superdocs_block_id:
                        current_superdocs_content = block.get(
                            "content",
                            "",
                        )
                        break

                result = await coordinator.execute_action(
                    mapping=mapping,
                    action=action,
                    content=item["content"],
                    session_id=f"sync-{mapping.mapping_id}",
                    document_html=superdocs_html,
                    current_superdocs_content=(
                        current_superdocs_content
                    ),
                )

                results.append(
                    {
                        **item,
                        **result,
                    }
                )

                # Only submit one SuperDocs job per synchronization run.
                # The job must wait for approval before another is submitted.
                break
              
        # ---------------------------------------------------------
        # 9. Return synchronization results
        # ---------------------------------------------------------

        return {
            "status": "completed",
            "page_id": page_id,
            "superdocs_document_id": (
                superdocs_document_id
            ),
            "notion_blocks": len(
                notion_blocks
            ),
            "superdocs_blocks": len(
                superdocs_blocks
            ),
            "mappings": len(mappings),
            "results": results,
        }

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )


@router.post("/finalize-superdocs")
async def finalize_superdocs_sync(
    mapping: BlockMapping,
    session_id: str,
    job_id: str,
    approved: bool,
    synced_content: str,
    changes: list[dict] | None = None,
):
    """
    Finalize a pending SuperDocs synchronization.

    The mapping is updated only after approval.
    """

    try:
        coordinator = SyncCoordinator()

        result = (
            await coordinator.finalize_superdocs_sync(
                mapping=mapping,
                session_id=session_id,
                job_id=job_id,
                approved=approved,
                synced_content=synced_content,
                changes=changes,
            )
        )

        return result

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )
    
@router.post("/approve-superdocs")
async def approve_superdocs_sync(
    mapping_id: str,
    job_id: str,
    approved: bool,
    session_id: str,
    synced_content: str,
    changes: list[dict] | None = None,
):
    """
    Approve or reject a pending SuperDocs synchronization.

    The mapping is updated only when the change is approved.
    """

    try:
        engine = SyncEngine()
        mappings = engine.load_mappings()

        mapping = next(
            (
                item
                for item in mappings
                if item.mapping_id == mapping_id
            ),
            None,
        )

        if mapping is None:
            raise HTTPException(
                status_code=404,
                detail=f"Mapping not found: {mapping_id}",
            )

        coordinator = SyncCoordinator()

        result = await coordinator.finalize_superdocs_sync(
            mapping=mapping,
            session_id=session_id,
            job_id=job_id,
            approved=approved,
            synced_content=synced_content,
            changes=changes,
        )

        return {
            "status": (
                "approved"
                if approved
                else "rejected"
            ),
            "mapping_id": mapping.mapping_id,
            "job_id": job_id,
            "result": result,
        }

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=str(exc),
        )