import json
import sqlite3
from pathlib import Path

from app.models.sync import BlockMapping


DATABASE_PATH = (
    Path(__file__).resolve().parent / "sync_state.db"
)


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS block_mappings (
            mapping_id TEXT PRIMARY KEY,
            notion_block_id TEXT NOT NULL,
            superdocs_block_id TEXT NOT NULL,
            content_hash TEXT DEFAULT '',
            last_synced_content TEXT DEFAULT '',
            notion_hash TEXT DEFAULT '',
            superdocs_hash TEXT DEFAULT '',
            last_synced_at TEXT NOT NULL
        )
        """
    )

    connection.commit()

    return connection


def save_mapping(mapping: BlockMapping) -> None:
    connection = get_connection()

    connection.execute(
        """
        INSERT OR REPLACE INTO block_mappings (
            mapping_id,
            notion_block_id,
            superdocs_block_id,
            content_hash,
            last_synced_content,
            notion_hash,
            superdocs_hash,
            last_synced_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            mapping.mapping_id,
            mapping.notion_block_id,
            mapping.superdocs_block_id,
            mapping.content_hash,
            mapping.last_synced_content,
            mapping.notion_hash,
            mapping.superdocs_hash,
            mapping.last_synced_at.isoformat(),
        ),
    )

    connection.commit()
    connection.close()


def get_mappings() -> list[BlockMapping]:
    connection = get_connection()

    rows = connection.execute(
        """
        SELECT *
        FROM block_mappings
        ORDER BY rowid
        """
    ).fetchall()

    connection.close()

    return [
        BlockMapping(
            mapping_id=row["mapping_id"],
            notion_block_id=row["notion_block_id"],
            superdocs_block_id=row["superdocs_block_id"],
            content_hash=row["content_hash"],
            last_synced_content=row[
                "last_synced_content"
            ],
            notion_hash=row["notion_hash"],
            superdocs_hash=row["superdocs_hash"],
            last_synced_at=row["last_synced_at"],
        )
        for row in rows
    ]


def delete_mappings() -> None:
    connection = get_connection()

    connection.execute(
        "DELETE FROM block_mappings"
    )

    connection.commit()
    connection.close()