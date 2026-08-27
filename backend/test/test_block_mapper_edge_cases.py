from app.services.block_mapper import BlockMapper


def test_notion_to_text_empty_block():
    block = {
        "id": "empty-1",
        "type": "paragraph",
        "paragraph": {
            "rich_text": []
        },
    }

    result = BlockMapper.notion_to_text(block)

    assert result == ""


def test_notion_to_text_missing_type():
    block = {
        "id": "missing-type"
    }

    result = BlockMapper.notion_to_text(block)

    assert result == ""


def test_notion_to_text_multiple_rich_text_items():
    block = {
        "id": "multi-text",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [
                {
                    "type": "text",
                    "plain_text": "Inspection ",
                },
                {
                    "type": "text",
                    "plain_text": "every ",
                },
                {
                    "type": "text",
                    "plain_text": "750 hours",
                },
            ]
        },
    }

    result = BlockMapper.notion_to_text(block)

    assert result == "Inspection every 750 hours"


def test_notion_to_superdocs_generates_hash():
    block = {
        "id": "notion-hash-1",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [
                {
                    "type": "text",
                    "plain_text": (
                        "Inspection every 750 hours"
                    ),
                }
            ]
        },
    }

    result = BlockMapper.notion_to_superdocs(block)

    assert (
        result["source_block_id"]
        == "notion-hash-1"
    )

    assert (
        result["content"]
        == "Inspection every 750 hours"
    )

    assert (
        result["content_hash"]
        == BlockMapper.content_hash(
            "Inspection every 750 hours"
        )
    )


def test_superdocs_to_notion_creates_paragraph():
    block = {
        "id": "superdocs-1",
        "content": "Inspection every 800 hours",
    }

    result = BlockMapper.superdocs_to_notion(block)

    assert result["object"] == "block"
    assert result["type"] == "paragraph"

    assert (
        result["paragraph"]["rich_text"][0][
            "text"
        ]["content"]
        == "Inspection every 800 hours"
    )


def test_superdocs_html_to_blocks_empty_html():
    result = BlockMapper.superdocs_html_to_blocks("")

    assert result == []


def test_superdocs_html_to_blocks_ignores_elements_without_chunk_id():
    html = """
    <p>No chunk id</p>
    <p data-chunk-id="chunk-1">
        Inspection every 750 hours
    </p>
    """

    result = BlockMapper.superdocs_html_to_blocks(
        html
    )

    assert len(result) == 1

    assert result[0]["id"] == "chunk-1"

    assert (
        result[0]["content"]
        == "Inspection every 750 hours"
    )


def test_superdocs_html_to_blocks_generates_hash():
    html = """
    <p data-chunk-id="chunk-hash">
        Inspection every 750 hours
    </p>
    """

    result = BlockMapper.superdocs_html_to_blocks(
        html
    )

    assert len(result) == 1

    expected_hash = BlockMapper.content_hash(
        "Inspection every 750 hours"
    )

    assert (
        result[0]["content_hash"]
        == expected_hash
    )


def test_serialize_is_deterministic():
    block = {
        "content": "Inspection every 750 hours",
        "id": "block-1",
        "type": "paragraph",
    }

    first = BlockMapper.serialize(block)
    second = BlockMapper.serialize(block)

    assert first == second


def test_content_hash_is_deterministic():
    content = "Inspection every 750 hours"

    first = BlockMapper.content_hash(content)
    second = BlockMapper.content_hash(content)

    assert first == second


def test_content_hash_changes_when_content_changes():
    first = BlockMapper.content_hash(
        "Inspection every 750 hours"
    )

    second = BlockMapper.content_hash(
        "Inspection every 800 hours"
    )

    assert first != second