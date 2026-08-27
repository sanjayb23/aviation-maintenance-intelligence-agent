from fastapi import APIRouter, UploadFile, File
import os
import uuid
import aiofiles


router = APIRouter()


UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@router.get("/")
async def root():
    return {
        "message": "Welcome to Aviation Maintenance Intelligence Agent 🚀"
    }


@router.get("/health")
async def health():
    return {
        "status": "healthy"
    }


@router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...)):
    document_id = str(uuid.uuid4())

    file_path = os.path.join(
        UPLOAD_FOLDER,
        f"{document_id}_{file.filename}"
    )

    async with aiofiles.open(file_path, "wb") as out_file:
        content = await file.read()
        await out_file.write(content)

    return {
        "document_id": document_id,
        "filename": file.filename,
        "content_type": file.content_type,
        "status": "uploaded"
    }