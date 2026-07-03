from agent.codegen import strip_fences


def test_bare_code_passes_through():
    assert strip_fences("import json\n") == "import json"


def test_strips_python_fence():
    raw = "```python\nimport json\nprint(1)\n```"
    assert strip_fences(raw) == "import json\nprint(1)"


def test_strips_plain_fence_with_chatter():
    raw = "Here you go:\n```\nx = 1\n```\nGood luck!"
    assert strip_fences(raw) == "x = 1"
