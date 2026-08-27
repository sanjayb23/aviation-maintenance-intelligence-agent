from datetime import datetime, timezone
from uuid import uuid4

from pydantic import BaseModel, Field


class BlockMapping(BaseModel):
    mapping_id: str = Field(default_factory=lambda: str(uuid4()))

    notion_block_id: str
    superdocs_block_id: str

    # Existing conflict-engine fields
    content_hash: str = ""
    last_synced_content: str = ""

    # Two-way sync tracking
    notion_hash: str = ""
    superdocs_hash: str = ""

    last_synced_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class SyncConflict(BaseModel):
    mapping_id: str
    block_id: str
    notion_content: str
    superdocs_content: str
    base_content: str
    resolution: str | None = None


class SyncState(BaseModel):
    page_id: str

    mappings: list[BlockMapping] = Field(
        default_factory=list
    )

    last_notion_sync: datetime | None = None
    last_superdocs_sync: datetime | None = None