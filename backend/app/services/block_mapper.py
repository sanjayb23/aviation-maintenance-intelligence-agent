import hashlib
import json

from bs4 import BeautifulSoup


class BlockMapper:
    """Convert and map blocks between Notion and SuperDocs."""

    @staticmethod
    def content_hash(content: str) -> str:
        return hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

    @staticmethod
    def notion_to_text(block: dict) -> str:
        block_type = block.get("type")

        if not block_type:
            return ""

        data = block.get(block_type, {})

        rich_text = data.get("rich_text", [])

        return "".join(
            item.get("plain_text", "")
            for item in rich_text
        ).strip()

    @staticmethod
    def notion_to_superdocs(block: dict) -> dict:
        content = BlockMapper.notion_to_text(block)

        return {
            "source_block_id": block.get("id"),
            "type": block.get("type"),
            "content": content,
            "content_hash": BlockMapper.content_hash(
                content
            ),
        }

    @staticmethod
    def superdocs_to_notion(block: dict) -> dict:
        content = block.get("content", "")

        return {
            "object": "block",
            "type": "paragraph",
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": content
                        },
                    }
                ],
            },
        }

    @staticmethod
    def superdocs_html_to_blocks(
        html: str,
    ) -> list[dict]:
        """
        Convert SuperDocs HTML into comparable blocks.

        SuperDocs stores block/chunk identifiers in
        data-chunk-id attributes.
        """

        soup = BeautifulSoup(
            html or "",
            "html.parser",
        )

        blocks = []

        for element in soup.find_all(
            attrs={"data-chunk-id": True}
        ):
            block_id = element.get(
                "data-chunk-id"
            )

            content = element.get_text(
                " ",
                strip=True,
            )

            if not block_id:
                continue

            blocks.append(
                {
                    "id": block_id,
                    "content": content,
                    "content_hash": (
                        BlockMapper.content_hash(
                            content
                        )
                    ),
                }
            )

        return blocks

    @staticmethod
    def serialize(block: dict) -> str:
        return json.dumps(
            block,
            sort_keys=True,
            ensure_ascii=False,
        )