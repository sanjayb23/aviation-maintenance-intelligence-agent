import asyncio

from app.services.superdocs_service import SuperDocsService


async def main():
    service = SuperDocsService()

    document_id = "4bc2b927-f52f-4e78-a9a4-999c736517e2"

    result = await service.get_document(
        document_id=document_id,
        include_html=True,
    )

    print("SUPERDOCS DOCUMENT:")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())