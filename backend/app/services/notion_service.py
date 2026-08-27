import os

import httpx
from dotenv import load_dotenv

load_dotenv()


class NotionService:
    """Server-side client for the Notion API."""

    BASE_URL = "https://api.notion.com/v1"

    def __init__(self) -> None:
        self.api_key = os.getenv("NOTION_API_KEY")

        if not self.api_key:
            raise RuntimeError("NOTION_API_KEY is not configured")

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json",
        }

    async def get_page_blocks(self, page_id: str) -> list[dict]:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.get(
                f"{self.BASE_URL}/blocks/{page_id}/children",
                headers=self._headers(),
            )

        response.raise_for_status()
        data = response.json()

        return data.get("results", [])

    async def append_blocks(
        self,
        page_id: str,
        blocks: list[dict],
    ) -> dict:
        payload = {
            "children": blocks,
        }

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.patch(
                f"{self.BASE_URL}/blocks/{page_id}/children",
                headers=self._headers(),
                json=payload,
            )

        response.raise_for_status()
        return response.json()

    async def update_block(
        self,
        block_id: str,
        content: str,
    ) -> dict:
        payload = {
            "paragraph": {
                "rich_text": [
                    {
                        "type": "text",
                        "text": {
                            "content": content,
                        },
                    }
                ]
            }
        }

        async with httpx.AsyncClient(
            timeout=60.0
        ) as client:
            response = await client.patch(
                f"{self.BASE_URL}/blocks/{block_id}",
                headers=self._headers(),
                json=payload,
            )

        response.raise_for_status()
        return response.json()
    