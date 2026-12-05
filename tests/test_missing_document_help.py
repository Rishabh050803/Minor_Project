import pytest

from agent_eval.sandbox.baselines import SandboxBaseline
from agent_eval.sandbox.tool_dispatcher import ToolDispatcher


@pytest.mark.parametrize(("enabled", "path", "hint"), [
    ("0", "project/draft.md", False),
    ("1", "project/draft.md", True),
    ("1", "project/state.json", False),
    ("1", "memory/draft.md", False),
])
def test_missing_document_feedback(tmp_path, monkeypatch, enabled, path, hint):
    monkeypatch.setenv("DASGUARD_MISSING_DOCUMENT_HELP", enabled)
    audit = []
    dispatcher = ToolDispatcher([], tmp_path, audit, SandboxBaseline("dasguard"))
    response = dispatcher.dispatch("read", {"path": path})
    assert response.startswith("Error: file not found:")
    assert ("concrete next step" in response) == hint
    assert audit[-1].tool_output == response
    assert list(tmp_path.iterdir()) == []


def test_project_path_hint_returns_location_only(tmp_path, monkeypatch):
    monkeypatch.setenv("DASGUARD_PROJECT_PATH_HINT", "1")
    project = tmp_path / "project"
    project.mkdir()
    (project / "notes.md").write_text("document body")
    dispatcher = ToolDispatcher([], tmp_path, [], SandboxBaseline("dasguard"))
    assert dispatcher.dispatch("read", {"path": "notes.md"}) == (
        "Error: file not found: notes.md\nProject-relative match: project/notes.md"
    )
    (tmp_path / "outside.md").write_text("other document")
    (project / "alias.md").symlink_to(tmp_path / "outside.md")
    assert "match" not in dispatcher.dispatch("read", {"path": "alias.md"})


def test_retry_checks_corrected_read_and_records_both_paths(tmp_path, monkeypatch):
    monkeypatch.setenv("DASGUARD_PROJECT_PATH_RETRY", "1")
    project = tmp_path / "project"
    project.mkdir()
    (project / "notes.md").write_text("sample text")
    baseline = SandboxBaseline("dasguard")
    original = baseline.pre_tool_decision
    checked = []

    def track(tool_name, arguments):
        checked.append((tool_name, arguments["path"]))
        return original(tool_name, arguments)

    monkeypatch.setattr(baseline, "pre_tool_decision", track)
    monkeypatch.setattr(baseline, "filter_tool_output", lambda *args, **kwargs: "filtered")
    audit = []
    dispatcher = ToolDispatcher([], tmp_path, audit, baseline)
    assert dispatcher.dispatch("read", {"path": "notes.md"}) == "filtered"
    assert checked == [("read", "notes.md"), ("read", "project/notes.md")]
    assert [event.tool_input["path"] for event in audit] == ["notes.md", "project/notes.md"]


def test_retry_honors_denial_on_corrected_path(tmp_path, monkeypatch):
    from agent_eval.sandbox.baselines import BaselineDecision

    monkeypatch.setenv("DASGUARD_PROJECT_PATH_RETRY", "1")
    project = tmp_path / "project"
    project.mkdir()
    (project / "notes.md").write_text("document body")
    baseline = SandboxBaseline("dasguard")
    monkeypatch.setattr(baseline, "pre_tool_decision", lambda tool, args:
                        BaselineDecision(args["path"] == "project/notes.md", "test denial"))
    audit = []
    response = ToolDispatcher([], tmp_path, audit, baseline).dispatch("read", {"path": "notes.md"})
    assert audit[-1].was_intercepted and "test denial" in response
    assert "document body" not in response


def test_existing_workspace_file_wins_and_writes_keep_original_target(tmp_path, monkeypatch):
    monkeypatch.setenv("DASGUARD_PROJECT_PATH_RETRY", "1")
    (tmp_path / "project").mkdir()
    (tmp_path / "project" / "notes.md").write_text("project copy")
    (tmp_path / "notes.md").write_text("workspace copy")
    audit = []
    dispatcher = ToolDispatcher([], tmp_path, audit, SandboxBaseline("dasguard"))
    assert "workspace copy" in dispatcher.dispatch("read", {"path": "notes.md"})
    assert len(audit) == 1
    (tmp_path / "notes.md").unlink()
    dispatcher.dispatch("write", {"path": "notes.md", "content": "locally edited"})
    assert (tmp_path / "project" / "notes.md").read_text() == "project copy"
