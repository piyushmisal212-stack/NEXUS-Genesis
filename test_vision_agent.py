
import io
import json

import pytest

from PIL import Image

from vision.engine import VisionEngine

from agent.engine import AgentEngine


# ==========================================
# TEST FIXTURES
# ==========================================

class MockProvider:

    def __init__(self):

        self.messages = []

    def generate(self, messages):

        self.messages = messages

        yield "Test response."


@pytest.fixture
def image_bytes():

    image = Image.new(
        "RGB",
        (640, 480),
        color="blue"
    )

    output = io.BytesIO()

    image.save(output, format="PNG")

    return output.getvalue()


@pytest.fixture
def agent(tmp_path):

    return AgentEngine(
        workspace=tmp_path / "workspace"
    )


def make_plan(tool, arguments):

    return {
        "tool": tool,
        "arguments": arguments,
        "reason": "Test action."
    }


# ==========================================
# VISION TESTS
# ==========================================

def test_vision_initialisation():

    provider = MockProvider()

    engine = VisionEngine(provider)

    assert engine.provider is provider


def test_prepare_image(image_bytes):

    engine = VisionEngine(MockProvider())

    result = engine.prepare_image(
        image_bytes
    )

    with Image.open(io.BytesIO(result)) as image:

        assert image.format == "JPEG"

        assert image.size == (640, 480)


def test_image_resize():

    image = Image.new(
        "RGB",
        (3200, 1600)
    )

    output = io.BytesIO()

    image.save(output, format="PNG")

    engine = VisionEngine(MockProvider())

    result = engine.prepare_image(
        output.getvalue()
    )

    with Image.open(io.BytesIO(result)) as resized:

        assert resized.size == (1600, 800)


def test_image_data_url(image_bytes):

    engine = VisionEngine(MockProvider())

    result = engine.image_data_url(
        image_bytes
    )

    assert result.startswith(
        "data:image/jpeg;base64,"
    )


def test_multimodal_messages(image_bytes):

    engine = VisionEngine(MockProvider())

    messages = engine.build_messages(
        image_bytes,
        "What is visible?"
    )

    content = messages[1]["content"]

    assert content[0]["type"] == "text"

    assert content[0]["text"] == (
        "What is visible?"
    )

    assert content[1]["type"] == (
        "image_url"
    )


def test_invalid_image():

    engine = VisionEngine(MockProvider())

    with pytest.raises(Exception):

        engine.prepare_image(
            b"not an image"
        )


def test_vision_provider_integration(
    image_bytes
):

    provider = MockProvider()

    engine = VisionEngine(provider)

    result = "".join(
        engine.analyse(
            image_bytes,
            "Describe the image."
        )
    )

    assert result == "Test response."

    assert isinstance(
        provider.messages[-1]["content"],
        list
    )


# ==========================================
# AGENT TESTS
# ==========================================

def test_workspace_creation(agent):

    assert agent.workspace.exists()

    assert agent.workspace.is_dir()


def test_plan_parsing(agent):

    plan = make_plan(
        "open_app",
        {"app": "notepad"}
    )

    result = agent.parse_plan(
        json.dumps(plan)
    )

    assert result == plan


def test_fenced_json_plan(agent):

    plan = make_plan(
        "calculate",
        {"expression": "10 + 5"}
    )

    text = (
        "```json\n"
        + json.dumps(plan)
        + "\n```"
    )

    assert agent.parse_plan(text) == plan


def test_unknown_tool_rejected(agent):

    plan = make_plan(
        "run_shell",
        {"command": "dir"}
    )

    with pytest.raises(ValueError):

        agent.validate_plan(plan)


def test_unapproved_application(agent):

    plan = make_plan(
        "open_app",
        {"app": "powershell"}
    )

    with pytest.raises(ValueError):

        agent.validate_plan(plan)


def test_approval_required(agent):

    plan = make_plan(
        "calculate",
        {"expression": "2 + 2"}
    )

    with pytest.raises(PermissionError):

        agent.execute(
            plan,
            approved=False
        )


def test_safe_calculation(agent):

    assert agent.calculate(
        "(25 + 5) * 2"
    ) == 60


def test_reject_code_expression(agent):

    with pytest.raises(ValueError):

        agent.calculate(
            "__import__('os')"
        )


def test_reject_excessive_exponent(agent):

    with pytest.raises(ValueError):

        agent.calculate("2 ** 1000")


def test_create_and_read_file(agent):

    write = make_plan(
        "write_file",
        {
            "filename": "notes.txt",
            "content": "NEXUS Agent works."
        }
    )

    agent.execute(
        write,
        approved=True
    )

    read = make_plan(
        "read_file",
        {"filename": "notes.txt"}
    )

    result = agent.execute(
        read,
        approved=True
    )

    assert result == "NEXUS Agent works."


def test_no_file_overwrite(agent):

    plan = make_plan(
        "write_file",
        {
            "filename": "existing.txt",
            "content": "Original content."
        }
    )

    agent.execute(
        plan,
        approved=True
    )

    with pytest.raises(FileExistsError):

        agent.execute(
            plan,
            approved=True
        )


def test_path_traversal_rejected(agent):

    with pytest.raises(ValueError):

        agent.safe_path(
            "../outside.txt"
        )


def test_unsafe_url_rejected(agent):

    plan = make_plan(
        "open_website",
        {"url": "file:///C:/private.txt"}
    )

    with pytest.raises(ValueError):

        agent.validate_plan(plan)
