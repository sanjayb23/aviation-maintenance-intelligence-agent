from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.services.export_service import ExportService


router = APIRouter(
    prefix="/exports",
    tags=["exports"],
)


class ExportRequest(BaseModel):
    document_id: str
    filename: str | None = None


export_service = ExportService()


@router.post(
    "/docx",
    status_code=202,
)
async def start_docx_export(
    request: ExportRequest,
):

    try:
        job = await export_service.create_job(
            document_id=request.document_id,
            filename=request.filename,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    return {
        "job_id": job.job_id,
        "status": job.status,
        "document_id": job.document_id,
        "filename": job.filename,
        "status_url": (
            f"/exports/{job.job_id}"
        ),
        "download_url": (
            f"/exports/"
            f"{job.job_id}/download"
        ),
    }


@router.get(
    "/{job_id}"
)
async def get_export_status(
    job_id: str,
):

    job = export_service.get_job(
        job_id
    )

    if job is None:

        raise HTTPException(
            status_code=404,
            detail="Export job not found.",
        )

    return job.to_dict()


@router.get(
    "/{job_id}/download"
)
async def download_export(
    job_id: str,
):

    job = export_service.get_job(
        job_id
    )

    if job is None:

        raise HTTPException(
            status_code=404,
            detail="Export job not found.",
        )

    if job.status == "failed":

        raise HTTPException(
            status_code=500,
            detail=(
                job.error
                or "Export failed."
            ),
        )

    if (
        job.status != "completed"
        or not job.file_path
    ):

        raise HTTPException(
            status_code=409,
            detail=(
                "Export is not ready. "
                f"Current status: {job.status}"
            ),
        )

    return FileResponse(
        path=job.file_path,
        media_type=(
            "application/"
            "vnd.openxmlformats-officedocument"
            ".wordprocessingml.document"
        ),
        filename=job.filename,
    )