from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills" / "agent-context-audit" / "scripts" / "context_scan.py"
spec = importlib.util.spec_from_file_location("context_scan", SCRIPT)
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def adapters(tmp: Path) -> Path:
    table = json.loads((SCRIPT.parent / "adapters.json").read_text(encoding="utf-8"))
    for agent in table["agents"]:
        agent["commands"] = []  # detect by home only, independent of what this machine has installed
        for spec_ in agent["homes"].values():
            spec_["env"] = []
            spec_["default"] = str(tmp / ("gemini" if agent["id"] in ("antigravity", "gemini-cli") else agent["id"]))
        agent["skill_roots"] = [r for r in agent["skill_roots"] if not r.startswith("~")]
        agent["global_instructions"] = [g for g in agent["global_instructions"] if not g.startswith("~")]
    return write(tmp / "adapters.json", json.dumps(table))


def run(tmp: Path, project: Path, source: Path) -> dict:
    out = tmp / "out"
    assert scan.main(["--adapters", str(adapters(tmp)), "--project", str(project), "--source-root", str(source), "--out", str(out)]) == 0
    result = json.loads((out / "scan.json").read_text(encoding="utf-8"))
    detected = {a["id"]: a["detected"] for a in result["agents"]}
    assert detected == {"claude": True, "codex": True, "opencode": False, "antigravity": True, "gemini-cli": True, "pi": True, "omp": False}
    return result


def has(findings, check, severity, fragment):
    return any(f["check"] == check and f["severity"] == severity and fragment in (f["path"] or "") for f in findings)


def test_scanner_finds_each_kind_of_lead_without_flagging_legitimate_layouts(tmp_path):
    project = tmp_path / "project"
    source = tmp_path / "source"
    claude, codex = tmp_path / "claude", tmp_path / "codex"
    write(source / "catalog" / "assets.yaml", "assets:\n  - {id: new-skill, kind: skill, status: active, replaces: [old-skill]}\n")

    # Hard limits: Claude MEMORY.md past 200 lines, Codex chain past the configured cap.
    memory = claude / "projects" / "p1" / "memory"
    write(memory / "MEMORY.md", "".join(f"- [n{i}](note.md) entry\n" for i in range(205)))
    write(memory / "note.md", f"Use old-skill here. See `{tmp_path / 'gone' / 'file.md'}`.\n")
    write(claude / "projects" / "p1" / "s.jsonl", json.dumps({"cwd": str(tmp_path / "moved-away")}) + "\n")
    # Codex counts only project files against its cap; the global file is outside it.
    write(codex / "config.toml", "project_doc_max_bytes = 100\n")
    write(codex / "AGENTS.md", "## Style\nshort\n" + "x" * 200 + "\n")
    write(project / "AGENTS.md", "y" * 120 + "\n")

    # Antigravity drops a rule without `trigger`; pi lists a skill path that is gone.
    write(tmp_path / "gemini" / "config" / "rules" / "loose.md", "No front matter.\n")
    write(tmp_path / "pi" / "settings.json", json.dumps({"skills": [str(tmp_path / "pi" / "skills" / "gone" / "SKILL.md")]}))

    # A shared section that drifted, and a mandated skill the host lacks.
    write(claude / "CLAUDE.md", "## Style\nlong\n\nAlways use `needed-skill` and `codex-only` here.\n")
    write(source / "skills" / "shared" / "needed-skill" / "SKILL.md", "---\nname: needed-skill\ndescription: d\ntargets: [codex, claude]\n---\n")
    write(source / "skills" / "codex" / "codex-only" / "SKILL.md", "---\nname: codex-only\ndescription: d\ntargets: [codex]\n---\n")

    # Skills: a leftover directory, a host container, a broken own link, a project-relative mention.
    skills = claude / "skills"
    (skills / "retired-thing" / "references").mkdir(parents=True)
    write(skills / "synced" / "group" / "inner" / "SKILL.md", "---\nname: inner\ndescription: d\n---\n")
    write(skills / "twin" / "SKILL.md", "---\nname: twin\ndescription: claude copy\n---\n")
    write(codex / "skills" / "twin" / "SKILL.md", "---\nname: twin\ndescription: codex copy\n---\n")
    write(source / "skills" / "shared" / "demo" / "SKILL.md", "---\nname: demo\ndescription: d\n---\nRead [guide](references/missing.md); run `scripts/ci.sh` in your repo.\n")
    (source / "skills" / "shared" / "demo" / "references").mkdir()
    write(project / "docs" / "a.md", "Last confirmed: 2020-01-01\n\n[b](b.md)\n")

    result = run(tmp_path, project, source)
    findings = result["findings"]
    claude_files = next(a for a in result["agents"] if a["id"] == "claude")["files"]

    assert has(findings, "limit", "error", "MEMORY.md")
    assert any(f["check"] == "limit" and "total 121 bytes" in f["message"] for f in findings)
    assert any(f["path"] == str(project / "AGENTS.md") for f in claude_files)  # no CLAUDE.md, so Claude reads AGENTS.md
    assert has(findings, "rule-dropped", "error", "loose.md")
    assert has(findings, "dead-reference", "warn", "settings.json")
    assert has(findings, "memory-orphan", "warn", "p1")
    assert has(findings, "retired-name", "warn", "note.md")
    assert has(findings, "dead-reference", "warn", "note.md")
    assert has(findings, "skill-leftover", "warn", "retired-thing")
    assert not has(findings, "skill-leftover", "warn", "synced")
    assert has(findings, "dead-reference", "warn", "demo")
    assert not any("scripts/ci.sh" in f["message"] for f in findings)
    assert has(findings, "dead-link", "warn", "a.md")
    assert has(findings, "section-drift", "info", "CLAUDE.md")
    assert has(findings, "skill-copies-differ", "info", "twin")
    assert any(f["check"] == "skill-not-installed" and "needed-skill" in f["message"] for f in findings)
    assert not any(f["check"] == "skill-not-installed" and "codex-only" in f["message"] for f in findings)
    assert has(findings, "stale-review", "info", "a.md")


def test_paths_that_cannot_be_checked_here_are_not_warnings():
    assert not scan.looks_like_path("release/vX.Y.Z")
    assert not scan.looks_like_path("%LOCALAPPDATA%\\tool\\x.json")
    assert not scan.looks_like_path("https://example.com/a.md")
    assert scan.looks_like_path("docs/guide.md")
    assert scan.missing_depth(Path("Q:/no-such-drive-root/x/y.md")) == 0
