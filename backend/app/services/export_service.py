from __future__ import annotations

import asyncio
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from app.services.superdocs_service import SuperDocsService


EXPORT_FOLDER = Path("uploads") / "exports"


@dataclass
class ExportJob:
    job_id: str
    document_id: str
    filename: str
    status: str = "queued"
    file_path: str | None = None
    error: str | None = None
    created_at: str = ""
    completed_at: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


class ExportService:
    """Manage asynchronous DOCX exports."""

    def __init__(
        self,
        superdocs_service: SuperDocsService | None = None,
    ):
        self.superdocs = (
            superdocs_service
            or SuperDocsService()
        )

        self.jobs: dict[str, ExportJob] = {}

        EXPORT_FOLDER.mkdir(
            parents=True,
            exist_ok=True,
        )

    @staticmethod
    def _safe_filename(
        filename: str | None,
        document_id: str,
    ) -> str:

        name = (
            filename
            or f"{document_id}.docx"
        ).strip()

        name = Path(name).name

        name = re.sub(
            r"[^A-Za-z0-9._-]+",
            "_",
            name,
        )

        if not name:
            name = f"{document_id}.docx"

        if not name.lower().endswith(".docx"):
            name += ".docx"

        return name

    async def create_job(
        self,
        document_id: str,
        filename: str | None = None,
    ) -> ExportJob:

        if not document_id.strip():
            raise ValueError(
                "document_id is required"
            )

        job_id = str(uuid4())

        job = ExportJob(
            job_id=job_id,
            document_id=document_id,
            filename=self._safe_filename(
                filename,
                document_id,
            ),
            created_at=(
                datetime.now(
                    timezone.utc
                ).isoformat()
            ),
        )

        self.jobs[job_id] = job

        asyncio.create_task(
            self.process_job(job_id)
        )

        return job

    async def process_job(
        self,
        job_id: str,
    ) -> None:

        job = self.jobs.get(job_id)

        if job is None:
            return

        job.status = "processing"

        try:
            document = (
                await self.superdocs.get_document(
                    document_id=job.document_id,
                    include_html=True,
                )
            )

            html = (
                document.get("html")
                or document.get(
                    "document_html"
                )
                or ""
            )

            if not html:
                raise ValueError(
                    "SuperDocs document HTML "
                    "was not returned by the API."
                )

            output_path = (
                EXPORT_FOLDER
                / f"{job.job_id}_{job.filename}"
            )

            await self.superdocs.export_docx(
                html=html,
                filename=job.filename,
                output_path=output_path,
            )

            job.file_path = str(
                output_path
            )

            job.status = "completed"

            job.completed_at = (
                datetime.now(
                    timezone.utc
                ).isoformat()
            )

        except Exception as exc:

            job.status = "failed"

            job.error = str(exc)

            job.completed_at = (
                datetime.now(
                    timezone.utc
                ).isoformat()
            )

    def get_job(
        self,
        job_id: str,
    ) -> ExportJob | None:

        return self.jobs.get(job_id)