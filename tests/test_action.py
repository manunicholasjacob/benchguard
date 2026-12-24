"""Guards on action.yml that a unit test can check without a runner.

The Action once interpolated ${{ inputs.run }} straight into a bash script. That broke on the
first command containing a double quote, and it is the documented script-injection vector on
pull_request triggers. These tests keep that from coming back, and keep the documented inputs
and outputs in step with the file. No YAML library is needed: the checks are line based.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACTION = (ROOT / "action.yml").read_text(encoding="utf-8")


def _run_bodies(text):
    """Yield the lines of every `run: |` block, keyed by the block's first line number."""
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = re.match(r"^(\s*)run:\s*\|\s*$", lines[i])
        if m:
            indent = len(m.group(1))
            body = []
            j = i + 1
            while j < len(lines) and (not lines[j].strip() or
                                      len(lines[j]) - len(lines[j].lstrip()) > indent):
                body.append(lines[j])
                j += 1
            yield i + 1, body
            i = j
        else:
            i += 1


def test_no_expression_is_interpolated_into_a_script_body():
    blocks = list(_run_bodies(ACTION))
    assert blocks, "found no run: | blocks; the parser no longer matches action.yml"
    for start, body in blocks:
        for line in body:
            assert "${{" not in line, f"run block at line {start} interpolates: {line.strip()}"


def test_every_input_reaches_the_shell_through_env():
    inputs = re.findall(r"^  ([a-z][a-z-]*):\s*$", ACTION.split("outputs:")[0].split("inputs:")[1],
                        re.MULTILINE)
    assert set(inputs) == {"run", "threads", "strict", "warn-only", "competing-fraction", "record"}
    for name in inputs:
        assert re.search(r"^\s+BG_[A-Z_]+: \$\{\{ inputs\.%s \}\}\s*$" % re.escape(name),
                         ACTION, re.MULTILINE), f"input {name} is not passed through env"


def test_benchguard_is_called_by_absolute_path_not_from_path():
    # Putting the venv on PATH would change which python the guarded benchmark runs with.
    assert '"$BG_BIN/benchguard"' in ACTION
    assert "GITHUB_PATH" not in ACTION


def test_documented_inputs_and_outputs_match_the_action():
    doc = (ROOT / "docs" / "github-action.md").read_text(encoding="utf-8")
    for name in ("run", "threads", "strict", "warn-only", "competing-fraction", "record",
                 "valid", "summary"):
        assert f"| `{name}` |" in doc, f"{name} is missing from docs/github-action.md"
