import os
import httpx
from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://api.superdocs.app"


async def start_export(html: str, filename: str) -> bytes:
    api_key = os.getenv("SUPERDOCS_API_KEY")

    if not api_key:
        raise RuntimeError(
            "SUPERDOCS_API_KEY is not configured"
        )

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    payload = {
        "html": html,
        "format": "docx",
        "filename": filename,
    }

    async with httpx.AsyncClient(
        timeout=120.0
    ) as client:
        response = await client.post(
            f"{BASE_URL}/v1/documents/export",
            headers=headers,
            json=payload,
        )

    response.raise_for_status()

    return response.content