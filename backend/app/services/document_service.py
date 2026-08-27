from bs4 import BeautifulSoup


class DocumentService:
    """Utilities for converting document HTML into syncable blocks."""

    @staticmethod
    def html_to_blocks(html: str) -> list[dict]:
        soup = BeautifulSoup(html, "html.parser")

        blocks = []

        for element in soup.find_all(
            ["p", "h1", "h2", "h3", "li"]
        ):
            content = element.get_text(
                " ",
                strip=True,
            )

            if not content:
                continue

            block_id = element.get("data-chunk-id")

            if not block_id:
                continue

            blocks.append(
                {
                    "id": block_id,
                    "content": content,
                }
            )

        return blocks