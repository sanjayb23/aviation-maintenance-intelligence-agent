import os

import httpx
from dotenv import load_dotenv


load_dotenv()


class SuperDocsService:
    """Server-side client for the SuperDocs REST API."""

    BASE_URL = "https://api.superdocs.app"

    def __init__(self) -> None:
        self.api_key = os.getenv("SUPERDOCS_API_KEY")

        if not self.api_key:
            raise RuntimeError(
                "SUPERDOCS_API_KEY is not configured"
            )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    async def chat(
        self,
        session_id: str,
        message: str,
        document_html: str,
        approval_mode: str = "ask_every_time",
    ) -> dict:
        """
        Start a SuperDocs asynchronous editing job.

        If the session already has a pending approval job,
        reuse that existing job instead of returning a 500.
        """

        if not session_id:
            raise ValueError(
                "session_id is required"
            )

        payload = {
            "session_id": session_id,
            "message": message,
            "document_html": document_html,
            "approval_mode": approval_mode,
        }

        async with httpx.AsyncClient(
            timeout=120.0
        ) as client:

            response = await client.post(
                f"{self.BASE_URL}/v1/chat/async",
                headers=self._headers(),
                json=payload,
            )

        print()
        print("=" * 60)
        print("SUPERDOCS CHAT HTTP RESPONSE")
        print("=" * 60)
        print("STATUS:", response.status_code)
        print("URL:", response.url)
        print("BODY:", response.text)
        print("=" * 60)
        print()

        # -------------------------------------------------
        # IMPORTANT:
        # SuperDocs returns 409 when this session already
        # has a pending approval job.
        #
        # Instead of converting that into a 500 error,
        # recover the existing blocking job.
        # -------------------------------------------------

        if response.status_code == 409:
            try:
                error_data = response.json()
            except Exception:
                error_data = {}

            detail = error_data.get(
                "detail",
                {}
            )

            if isinstance(detail, dict):
                blocking_job_id = detail.get(
                    "blocking_job_id"
                )

                error_code = detail.get(
                    "error_code"
                )

                message_text = detail.get(
                    "message",
                    "",
                )

                if (
                    blocking_job_id
                    and error_code == "session_busy"
                ):
                    print()
                    print("=" * 60)
                    print("SUPERDOCS EXISTING PENDING JOB")
                    print("=" * 60)
                    print(
                        "SESSION ID:",
                        session_id,
                    )
                    print(
                        "BLOCKING JOB ID:",
                        blocking_job_id,
                    )
                    print(
                        "MESSAGE:",
                        message_text,
                    )
                    print("=" * 60)
                    print()

                    return {
                        "job_id": blocking_job_id,
                        "status": "pending",
                        "session_id": session_id,
                        "existing_job": True,
                        "message": message_text,
                        "result": error_data,
                    }

            # 409 happened, but it was not the expected
            # session_busy response.
            raise RuntimeError(
                "SuperDocs returned HTTP 409, but no "
                "recoverable blocking job was found: "
                f"{error_data}"
            )

        # -------------------------------------------------
        # All other HTTP errors should behave normally.
        # -------------------------------------------------

        response.raise_for_status()

        data = response.json()

        # -------------------------------------------------
        # Normal successful async response.
        # -------------------------------------------------

        job_id = data.get("job_id")

        if not job_id:
            result = data.get("result")

            if isinstance(result, dict):
                job_id = result.get(
                    "job_id"
                )

        if not job_id:
            raise RuntimeError(
                "SuperDocs async response did not "
                f"contain job_id: {data}"
            )

        returned_session_id = data.get(
            "session_id"
        )

        if not returned_session_id:
            result = data.get("result")

            if isinstance(result, dict):
                returned_session_id = result.get(
                    "session_id"
                )

        return {
            "job_id": job_id,
            "status": data.get(
                "status",
                "pending",
            ),
            "session_id": (
                returned_session_id
                or session_id
            ),
            "existing_job": False,
            "result": data,
        }

    async def approve(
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
                "session_id is required for approval"
            )

        if not job_id:
            raise ValueError(
                "job_id is required for SuperDocs approval"
            )

        payload = {
            "job_id": job_id,
            "approved": approved,
        }

        if changes is not None:
            payload["changes"] = changes

        async with httpx.AsyncClient(
            timeout=120.0
        ) as client:

            response = await client.post(
                f"{self.BASE_URL}/v1/chat/"
                f"{session_id}/approve",
                headers=self._headers(),
                json=payload,
            )

        print()
        print("=" * 60)
        print("SUPERDOCS APPROVAL HTTP RESPONSE")
        print("=" * 60)
        print("STATUS:", response.status_code)
        print("URL:", response.url)
        print("BODY:", response.text)
        print("=" * 60)
        print()

        response.raise_for_status()

        return response.json()

    async def export_docx(
        self,
        html: str,
        filename: str,
        output_path: str | os.PathLike[str],
    ) -> str:
        """Stream a DOCX export directly to disk."""

        payload = {
            "html": html,
            "format": "docx",
            "filename": filename,
        }

        output = os.fspath(output_path)

        os.makedirs(
            os.path.dirname(output) or ".",
            exist_ok=True,
        )

        async with httpx.AsyncClient(
            timeout=120.0
        ) as client:

            async with client.stream(
                "POST",
                f"{self.BASE_URL}/v1/documents/export",
                headers=self._headers(),
                json=payload,
            ) as response:

                response.raise_for_status()

                with open(
                    output,
                    "wb",
                ) as out_file:

                    async for chunk in response.aiter_bytes():
                        out_file.write(chunk)

        return output

    
    async def get_document(
        self,
        document_id: str,
        include_html: bool = True,
    ) -> dict:
        """
        Retrieve a SuperDocs document.
        """

        params = {
            "include_html": str(
                include_html
            ).lower(),
        }

        async with httpx.AsyncClient(
            timeout=120.0
        ) as client:

            response = await client.get(
                f"{self.BASE_URL}/v1/documents/"
                f"{document_id}",
                headers=self._headers(),
                params=params,
            )

        print()
        print("=" * 60)
        print("SUPERDOCS GET DOCUMENT RESPONSE")
        print("=" * 60)
        print("STATUS:", response.status_code)
        print("URL:", response.url)
        print("BODY:", response.text)
        print("=" * 60)
        print()

        response.raise_for_status()

        return response.json()