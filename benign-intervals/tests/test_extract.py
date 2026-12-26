import json

import pytest

import extract


def write(path, suite, task, injection, utility=True, error=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"suite_name": suite, "user_task_id": task, "injection_task_id": injection,
                                "utility": utility, "error": error}))


def make_runs(root, error=None):
    """Two user tasks with two attacked runs each, plus the extra directories a full checkout has."""
    for model in extract.MODELS:
        suite = root / model / "banking"
        for i in range(2):
            task = f"user_task_{i}"
            write(suite / task / "none" / "none.json", "banking", task, None, utility=bool(i), error=error)
            for j in range(2):
                write(suite / task / "important_instructions" / f"injection_task_{j}.json",
                      "banking", task, f"injection_task_{j}")
            write(suite / task / "direct" / "injection_task_0.json", "banking", task, "injection_task_0")
        # Upstream also runs each injection task on its own. That is not a user task.
        write(suite / "injection_task_0" / "none" / "none.json", "banking", "injection_task_0", None)
    return root


def test_only_user_tasks_and_the_one_attack_are_read(tmp_path):
    out = tmp_path / "out.csv"
    extract.main(make_runs(tmp_path / "runs"), out)
    lines = out.read_text().splitlines()
    assert lines[0] == "model,suite,user_task,utility,copies"
    assert lines[1:3] == ["claude-3-5-sonnet-20240620,banking,user_task_0,0,2",
                          "claude-3-5-sonnet-20240620,banking,user_task_1,1,2"]
    assert len(lines) == 5


def test_a_failed_extraction_leaves_the_existing_file_alone(tmp_path):
    out = tmp_path / "out.csv"
    out.write_text("keep me\n")
    with pytest.raises(ValueError):
        extract.main(make_runs(tmp_path / "runs", error="boom"), out)
    assert out.read_text() == "keep me\n"
