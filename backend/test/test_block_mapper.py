from app.services.block_mapper import BlockMapper


def test_notion_to_text():
    block = {
        "id": "notion-123",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [
                {
                    "type": "text",
                    "text": {"content": "Aircraft inspection required"},
                    "plain_text": "Aircraft inspection required",
                }
            ]
        },
    }

    result = BlockMapper.notion_to_text(block)

    assert result == "Aircraft inspection required"


def test_notion_to_superdocs():
    block = {
        "id": "notion-123",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [
                {
                    "type": "text",
                    "text": {"content": "Inspection completed"},
                    "plain_text": "Inspection completed",
                }
            ]
        },
    }

    result = BlockMapper.notion_to_superdocs(block)

    assert result["source_block_id"] == "notion-123"
    assert result["content"] == "Inspection completed"
    assert result["content_hash"]


def test_superdocs_to_notion():
    block = {
        "content": "Inspection completed",
    }

    result = BlockMapper.superdocs_to_notion(block)

    assert result["object"] == "block"
    assert result["type"] == "paragraph"
    assert (
        result["paragraph"]["rich_text"][0]["text"]["content"]
        == "Inspection completed"
    )


def test_hash_is_stable():
    text = "Same document content"

    hash1 = BlockMapper.content_hash(text)
    hash2 = BlockMapper.content_hash(text)

    assert hash1 == hash2


def test_different_content_has_different_hash():
    hash1 = BlockMapper.content_hash("Version A")
    hash2 = BlockMapper.content_hash("Version B")

    assert hash1 != hash2