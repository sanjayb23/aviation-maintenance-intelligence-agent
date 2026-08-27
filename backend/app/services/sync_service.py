import hashlib

from app.database.database import get_mappings, save_mapping
from app.models.sync import BlockMapping, SyncConflict
from app.services.block_mapper import BlockMapper


def detect_conflict(
    mapping: BlockMapping,
    notion_content: str,
    superdocs_content: str,
) -> SyncConflict | None:
    """
    Compare both sides against the last successfully
    synchronized version.

    Rules:
    1. Neither side changed -> no conflict
    2. Only Notion changed -> sync to SuperDocs
    3. Only SuperDocs changed -> sync to Notion
    4. Both changed identically -> no conflict
    5. Both changed differently -> conflict
    """

    base = mapping.last_synced_content

    notion_changed = notion_content != base
    superdocs_changed = superdocs_content != base

    if not notion_changed and not superdocs_changed:
        return None

    if notion_changed and not superdocs_changed:
        return None

    if not notion_changed and superdocs_changed:
        return None

    if notion_content == superdocs_content:
        return None

    return SyncConflict(
        mapping_id=mapping.mapping_id,     
        block_id=mapping.notion_block_id,
        notion_content=notion_content,
        superdocs_content=superdocs_content,
        base_content=base,
        resolution=None,
    )


def resolve_conflict(
    conflict: SyncConflict,
    resolution: str,
) -> str:
    """
    Resolve a conflict using an explicit human-approved
    decision.
    """

    if resolution == "notion":
        conflict.resolution = "notion"
        return conflict.notion_content

    if resolution == "superdocs":
        conflict.resolution = "superdocs"
        return conflict.superdocs_content

    if resolution == "manual":
        conflict.resolution = "manual"
        raise ValueError(
            "Manual resolution requires merged content."
        )

    raise ValueError(
        "Invalid resolution. Use: notion, superdocs, or manual."
    )


class SyncEngine:
    """
    Coordinates block mapping, synchronization decisions,
    conflict detection, and sync-state persistence.

    External API calls stay outside this class.
    """

    def __init__(self):
        self.mapper = BlockMapper()

    def save_mapping(
        self,
        mapping: BlockMapping,
    ) -> None:
        save_mapping(mapping)

    def load_mappings(self) -> list[BlockMapping]:
        return get_mappings()

    def create_mappings(
        self,
        notion_blocks: list[dict],
        superdocs_blocks: list[dict],
    ) -> list[BlockMapping]:
        """
        Create initial block mappings by matching blocks
        using their text content.
        """

        mappings = []

        superdocs_by_content = {
            block.get("content", "").strip(): block
            for block in superdocs_blocks
            if block.get("content", "").strip()
        }

        for notion_block in notion_blocks:
            notion_id = notion_block.get("id")

            notion_content = self.mapper.notion_to_text(
                notion_block
            ).strip()

            if not notion_id or not notion_content:
                continue

            superdocs_block = superdocs_by_content.get(
                notion_content
            )

            if not superdocs_block:
                continue

            superdocs_id = superdocs_block.get("id")

            if not superdocs_id:
                continue

            content_hash = hashlib.sha256(
                notion_content.encode("utf-8")
            ).hexdigest()

            mapping = BlockMapping(
                notion_block_id=notion_id,
                superdocs_block_id=superdocs_id,
                content_hash=content_hash,
                last_synced_content=notion_content,
                notion_hash=content_hash,
                superdocs_hash=content_hash,
            )

            self.save_mapping(mapping)
            mappings.append(mapping)

        return mappings

    def prepare_notion_blocks(
        self,
        notion_blocks: list[dict],
    ) -> list[dict]:
        return [
            self.mapper.notion_to_superdocs(block)
            for block in notion_blocks
        ]

    def detect_block_conflicts(
        self,
        mappings,
        notion_blocks: list[dict],
        superdocs_blocks: list[dict],
    ):
        conflicts = []

        notion_by_id = {
            block.get("id"): block
            for block in notion_blocks
        }

        superdocs_by_id = {
            block.get("id"): block
            for block in superdocs_blocks
        }

        for mapping in mappings:
            notion_block = notion_by_id.get(
                mapping.notion_block_id
            )

            superdocs_block = superdocs_by_id.get(
                mapping.superdocs_block_id
            )

            if not notion_block or not superdocs_block:
                continue

            notion_content = self.mapper.notion_to_text(
                notion_block
            )

            superdocs_content = superdocs_block.get(
                "content",
                "",
            )

            conflict = detect_conflict(
                mapping,
                notion_content,
                superdocs_content,
            )

            if conflict:
                conflicts.append(conflict)

        return conflicts

    def determine_sync_action(
        self,
        mapping: BlockMapping,
        notion_content: str,
        superdocs_content: str,
    ) -> str:
        """
        Determine the required synchronization action.

        Returns:
            none
            to_superdocs
            to_notion
            conflict
        """

        base = mapping.last_synced_content

        notion_changed = notion_content != base
        superdocs_changed = superdocs_content != base

        if not notion_changed and not superdocs_changed:
            return "none"

        if notion_changed and not superdocs_changed:
            return "to_superdocs"

        if not notion_changed and superdocs_changed:
            return "to_notion"

        if notion_content == superdocs_content:
            return "none"

        return "conflict"

    def sync_block(
        self,
        mapping: BlockMapping,
        notion_content: str,
        superdocs_content: str,
    ) -> dict:
        """
        Determine and prepare synchronization for one block.

        No external API changes are performed here.
        """

        action = self.determine_sync_action(
            mapping,
            notion_content,
            superdocs_content,
        )

        if action == "none":
            return {
                "action": "none",
                "content": mapping.last_synced_content,
            }

        if action == "to_superdocs":
            return {
                "action": "to_superdocs",
                "content": notion_content,
            }

        if action == "to_notion":
            return {
                "action": "to_notion",
                "content": superdocs_content,
            }

        if action == "conflict":
            conflict = detect_conflict(
                mapping,
                notion_content,
                superdocs_content,
            )

            return {
                "action": "conflict",
                "conflict": conflict,
            }

        raise ValueError(
            f"Unknown synchronization action: {action}"
        )

    def build_sync_plan(
        self,
        mappings: list[BlockMapping],
        notion_blocks: list[dict],
        superdocs_blocks: list[dict],
    ) -> list[dict]:
        """
        Build a synchronization plan for all mapped blocks.

        No external changes are performed.
        """

        plan = []

        notion_by_id = {
            block.get("id"): block
            for block in notion_blocks
        }

        superdocs_by_id = {
            block.get("id"): block
            for block in superdocs_blocks
        }

        for mapping in mappings:
            notion_block = notion_by_id.get(
                mapping.notion_block_id
            )

            superdocs_block = superdocs_by_id.get(
                mapping.superdocs_block_id
            )

            if not notion_block or not superdocs_block:
                continue

            notion_content = self.mapper.notion_to_text(
                notion_block
            )

            superdocs_content = superdocs_block.get(
                "content",
                "",
            )

            result = self.sync_block(
                mapping,
                notion_content,
                superdocs_content,
            )

            plan.append(
                {
                    "mapping_id": mapping.mapping_id,
                    "notion_block_id": (
                        mapping.notion_block_id
                    ),
                    "superdocs_block_id": (
                        mapping.superdocs_block_id
                    ),
                    **result,
                }
            )

        return plan

    def mark_synced(
        self,
        mapping: BlockMapping,
        content: str,
    ) -> BlockMapping:
        """
        Update mapping after successful synchronization.
        """

        content_hash = self.mapper.content_hash(
            content
        )

        mapping.last_synced_content = content
        mapping.content_hash = content_hash
        mapping.notion_hash = content_hash
        mapping.superdocs_hash = content_hash

        save_mapping(mapping)

        return mapping