#!/usr/bin/env python3
"""Collect evidence about what coding agents load: instructions, skills, memory, docs.

Read-only except for <out>/scan.json. Standard library only (Python 3.10+).
Findings are leads for an agent or human to judge, not verdicts.

  context_scan.py [--project ROOT ...] [--source-root REPO] [--out DIR]
                  [--agents ID,ID] [--adapters FILE] [--stale-days N]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEXT_LIMIT = 4 * 1024 * 1024
NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
CODE_SPAN_RE = re.compile(r"`([^`\n]+)`")
LINK_RE = re.compile(r"\[[^\]\n]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
DATE_FIELD_RES = (
    re.compile(r"^\s*(?:>\s*)?(?:Last confirmed|Last reviewed|Reviewed)\s*[:：]\s*(\d{4}-\d{2}-\d{2})", re.I | re.M),
    re.compile(r"^\s*(?:last_reviewed|reviewed)\s*:\s*['\"]?(\d{4}-\d{2}-\d{2})", re.M),
)
PARA_MIN = 60


class Scan:
    def __init__(self) -> None:
        self.findings: list[dict] = []
        self.texts: dict[Path, str] = {}

    def add(self, check: str, severity: str, path: Path | str | None, message: str, line: int | None = None, **extra) -> None:
        item = {"check": check, "severity": severity, "path": str(path) if path else None, "line": line, "message": message}
        item.update({k: v for k, v in extra.items() if v is not None})
        self.findings.append(item)

    def read(self, path: Path) -> str | None:
        if path in self.texts:
            return self.texts[path]
        try:
            if not path.is_file() or path.stat().st_size > TEXT_LIMIT:
                return None
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        self.texts[path] = text
        return text


# --- small helpers ---


def expand(template: str, homes: dict[str, Path]) -> Path:
    for key, value in homes.items():
        template = template.replace("{" + key + "}", str(value))
    return Path(os.path.expanduser(template))


def resolve_home(spec: dict) -> Path:
    for env in spec.get("env", []):
        value = os.environ.get(env)
        if value:
            return Path(os.path.expanduser(value)) / spec.get("env_suffix", "")
    return Path(os.path.expanduser(spec["default"]))


def line_of(text: str, index: int) -> int:
    return text.count("\n", 0, index) + 1


def prose_spans(text: str):
    """Yield (offset, chunk) for text outside fenced code blocks."""
    offset, fence = 0, None
    for raw in text.splitlines(keepends=True):
        match = FENCE_RE.match(raw)
        if match:
            marker = match.group(1)[0]
            fence = None if fence == marker else (fence or marker)
        elif fence is None:
            yield offset, raw
        offset += len(raw)


def frontmatter(text: str) -> dict[str, str]:
    """Parse the simple `key: value` front matter that SKILL.md files use."""
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    fields: dict[str, str] = {}
    key = None
    for raw in text[3:end].splitlines():
        match = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", raw)
        if match:
            key, value = match.group(1), match.group(2).strip()
            fields[key] = "" if value in (">", "|", ">-", "|-") else value.strip("'\"")
        elif key and raw.startswith((" ", "\t")):
            fields[key] = (fields[key] + " " + raw.strip()).strip()
    return fields


def looks_like_path(ref: str) -> bool:
    ref = ref.strip()
    if not ref or " " in ref or len(ref) > 200:
        return False
    if re.match(r"^[a-z][a-z0-9+.-]*://", ref, re.I) or ref.startswith(("#", "mailto:")):
        return False
    if any(ch in ref for ch in "*?<>{}$|%\"'") or ref.startswith("-"):
        return False
    if re.search(r"YYYY|X\.Y\.Z|\.\.\.|@version", ref):
        return False
    if ref.startswith(("~/", "./", "../")) or re.match(r"^[A-Za-z]:[\\/]", ref):
        return True
    if "/" not in ref and "\\" not in ref:
        return False
    tail = re.split(r"[\\/]", ref.rstrip("/\\"))[-1]
    return ref.endswith(("/", "\\")) or bool(re.search(r"\.[A-Za-z0-9]{1,6}$", tail))


def paragraphs(text: str):
    """Yield (line, normalized paragraph) outside code fences."""
    buf: list[str] = []
    start = 1
    lineno = 0
    for offset, raw in prose_spans(text + "\n\n"):
        lineno = line_of(text, offset) if offset < len(text) else lineno + 1
        if raw.strip():
            if not buf:
                start = lineno
            buf.append(raw.strip())
            continue
        if buf:
            norm = re.sub(r"\s+", " ", " ".join(buf)).strip().lower()
            if len(norm) >= PARA_MIN:
                yield start, norm
            buf = []


def grams(text: str, size: int = 4) -> set[str]:
    return {text[i : i + size] for i in range(max(len(text) - size + 1, 1))}


# --- inventory ---


def load_adapters(path: Path, only: set[str] | None) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    return [a for a in data["agents"] if not only or a["id"] in only]


def rule_files(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*.md") if p.is_file()) if root.is_dir() else []


def project_instruction_files(adapter: dict, project: Path) -> list[Path]:
    spec = adapter.get("project_instructions", {})
    found: list[Path] = []
    for names in (spec.get("names", []), spec.get("fallback_names", [])):
        if found:  # fallback names load only when no primary file exists
            break
        for name in names:
            candidate = project / name
            if candidate.is_file():
                found.append(candidate)
                if spec.get("one_per_directory"):
                    break
    for rules in spec.get("rules_dirs", []):
        found.extend(rule_files(project / rules))
    return found


def detect(adapter: dict, homes: dict[str, Path]) -> bool:
    """A shared home (two agents use ~/.gemini) is not enough; the command must exist too when one is named."""
    if not any(home.exists() for home in homes.values()):
        return False
    commands = adapter.get("commands")
    return not commands or any(shutil.which(c) for c in commands)


def inventory(scan: Scan, adapters: list[dict], projects: list[Path]) -> list[dict]:
    result = []
    for adapter in adapters:
        homes = {key: resolve_home(spec) for key, spec in adapter.get("homes", {}).items()}
        detected = detect(adapter, homes)
        entry = {"id": adapter["id"], "detected": detected, "homes": {k: str(v) for k, v in homes.items()}, "files": []}
        result.append(entry)
        if not detected:
            continue
        globals_ = [expand(t, homes) for t in adapter.get("global_instructions", [])]
        existing = [p for p in globals_ if p.is_file() and p.stat().st_size > 0]
        if adapter.get("global_first_nonempty_only"):
            existing = existing[:1]
        for template in adapter.get("global_rules_dirs", []):
            existing.extend(rule_files(expand(template, homes)))
        for path in existing:
            entry["files"].append({"role": "global-instructions", "path": str(path)})
        for project in projects:
            for path in project_instruction_files(adapter, project):
                entry["files"].append({"role": "project-instructions", "path": str(path), "project": str(project)})
        check_rule_frontmatter(scan, adapter, entry)
        check_config_paths(scan, adapter, homes)
        for template in adapter.get("skill_roots", []):
            root = expand(template, homes)
            if root.is_dir():
                entry["files"].append({"role": "skill-root", "path": str(root)})
        for project in projects:
            for rel in adapter.get("project_skill_roots", []):
                if (project / rel).is_dir():
                    entry["files"].append({"role": "skill-root", "path": str(project / rel), "project": str(project)})
        memory = adapter.get("memory")
        if memory:
            root = expand(memory["root"], homes)
            entry["memory"] = {"kind": memory["kind"], "root": str(root), "exists": root.exists()}
        for item in entry["files"]:
            path = Path(item["path"])
            text = scan.read(path) if path.is_file() else None
            if text is not None:
                item["lines"] = text.count("\n") + 1
                item["bytes"] = len(text.encode("utf-8"))
        entry["limits"] = adapter.get("limits", [])
        entry["config"] = read_limits_from_config(adapter, homes)
    return result


def check_rule_frontmatter(scan: Scan, adapter: dict, entry: dict) -> None:
    key = adapter.get("rules_require_frontmatter")
    if not key:
        return
    for item in entry["files"]:
        path = Path(item["path"])
        if path.parent.name == "rules" and key not in frontmatter(scan.read(path) or ""):
            scan.add("rule-dropped", "error", path, f"{adapter['id']} silently ignores a rule file without `{key}` front matter", agent=adapter["id"])


def check_config_paths(scan: Scan, adapter: dict, homes: dict[str, Path]) -> None:
    """Paths an agent's settings list explicitly, e.g. pi's settings.json skills[]."""
    for spec in adapter.get("config_path_lists", []):
        path = expand(spec["file"], homes)
        try:
            entries = json.loads(path.read_text(encoding="utf-8")).get(spec["json_key"], [])
        except (OSError, ValueError, AttributeError):
            continue
        for value in entries if isinstance(entries, list) else []:
            if isinstance(value, str) and not Path(os.path.expanduser(value)).exists():
                scan.add("dead-reference", "warn", path, f"{spec['json_key']} lists `{value}`, which does not exist", agent=adapter["id"])


def tokens(text: str) -> int:
    """Rough token estimate: CJK characters count about one token each, other text about four characters per token."""
    cjk = sum(1 for ch in text if "　" <= ch <= "鿿" or "가" <= ch <= "힯")
    return cjk + (len(text) - cjk + 3) // 4


def read_limits_from_config(adapter: dict, homes: dict[str, Path]) -> dict:
    out = {}
    for key, spec in adapter.get("config_overrides", {}).items():
        path = expand(spec["file"], homes)
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        match = re.search(spec["pattern"], text, re.M)
        if match:
            out[key] = int(match.group(1))
    return out


# --- checks ---


def check_limits(scan: Scan, inv: list[dict]) -> None:
    for agent in inv:
        files = agent["files"]
        for limit in agent.get("limits", []):
            kind = limit["kind"]
            if kind in ("instruction_file_lines", "instruction_file_bytes"):
                unit = "lines" if kind.endswith("lines") else "bytes"
                for item in files:
                    if item["role"].endswith("instructions") and item.get(unit, 0) > limit["max"]:
                        scan.add("limit", limit["severity"], item["path"], f"{agent['id']}: {item[unit]} {unit}; {limit['note']}", agent=agent["id"])
            elif kind == "combined_instruction_bytes":
                cap = agent["config"].get(limit.get("config_key", ""), limit["max"])
                globals_ = [i for i in files if i["role"] == "global-instructions"] if limit.get("include_global", True) else []
                projects = {i.get("project") for i in files if i["role"] == "project-instructions"} or {None}
                for project in projects:
                    chain = globals_ + [i for i in files if i["role"] == "project-instructions" and i.get("project") == project]
                    total = sum(i.get("bytes", 0) for i in chain)
                    if chain and total > cap:
                        where = project or "global"
                        scan.add("limit", limit["severity"], chain[-1]["path"], f"{agent['id']}: instructions for {where} total {total} bytes, over {cap}; {limit['note']}", agent=agent["id"])
            elif kind == "combined_instruction_tokens":
                roles = ("global-instructions", "project-instructions") if limit.get("include_project", True) else ("global-instructions",)
                chain = [i for i in files if i["role"] in roles]
                total = sum(tokens(scan.read(Path(i["path"])) or "") for i in chain)
                if chain and total > limit["max"]:
                    scan.add("limit", limit["severity"], chain[0]["path"], f"{agent['id']}: always-loaded instructions are about {total} tokens, over {limit['max']}; {limit['note']}", agent=agent["id"])


def check_skills(scan: Scan, inv: list[dict]) -> dict[str, set[str]]:
    """Check installed skills; return the skill names installed for each agent."""
    by_name: dict[str, set[Path]] = {}
    installed: dict[str, set[str]] = {}
    checked: set[str] = set()
    for agent in inv:
        names = installed.setdefault(agent["id"], set())
        listing = next((l for l in agent.get("limits", []) if l["kind"] == "skill_listing_chars"), None)
        for item in agent["files"]:
            if item["role"] != "skill-root":
                continue
            for skill_md in sorted(Path(item["path"]).rglob("SKILL.md")):
                names.add(frontmatter(scan.read(skill_md) or "").get("name") or skill_md.parent.name)
            for skill_md in sorted(Path(item["path"]).glob("*/SKILL.md")):
                meta = frontmatter(scan.read(skill_md) or "")
                shown = len(meta.get("description", "")) + len(meta.get("when_to_use", ""))
                if listing and shown > listing["max"]:
                    scan.add("limit", listing["severity"], skill_md, f"{agent['id']}: listing text is {shown} chars; {listing['note']}", agent=agent["id"])
            if item["path"] in checked:  # roots shared by several agents are checked once
                continue
            checked.add(item["path"])
            for child in sorted(Path(item["path"]).iterdir()):
                if child.is_symlink() and not child.exists():
                    scan.add("skill-leftover", "warn", child, "dangling link in a skill root")
                # A directory holding nested skills is a host-managed container, not a leftover.
                elif child.is_dir() and not child.name.startswith(".") and not any(child.rglob("SKILL.md")):
                    scan.add("skill-leftover", "warn", child, "skill directory has no SKILL.md; an uninstall or retirement probably left it behind")
            for skill_md in sorted(Path(item["path"]).glob("*/SKILL.md")):
                meta = frontmatter(scan.read(skill_md) or "")
                name, desc = meta.get("name", ""), meta.get("description", "")
                by_name.setdefault(name or skill_md.parent.name, set()).add(skill_md)
                if not name or not NAME_RE.match(name) or name != skill_md.parent.name:
                    scan.add("skill-frontmatter", "warn", skill_md, f"name {name!r} is invalid or differs from directory {skill_md.parent.name!r}")
                if not desc:
                    scan.add("skill-frontmatter", "warn", skill_md, "missing description; some agents skip such a skill")
                elif len(desc) > 1024:
                    scan.add("skill-frontmatter", "warn", skill_md, f"description is {len(desc)} chars; the Agent Skills spec allows 1024")
    for name, paths in by_name.items():
        copies = sorted(paths)
        digests = {hashlib.sha256(scan.read(p).encode("utf-8")).hexdigest() for p in copies if scan.read(p) is not None}
        if len(digests) > 1:
            scan.add("skill-copies-differ", "info", copies[0], f"skill {name!r} has {len(copies)} installed copies with {len(digests)} different SKILL.md versions; intended per-host variants also look like this", copies=[str(p) for p in copies])
    return installed


def source_targets(scan: Scan, source_root: Path | None) -> dict[str, set[str]]:
    """Skill name -> hosts its canonical source declares in `targets:`."""
    out: dict[str, set[str]] = {}
    if source_root and (source_root / "skills").is_dir():
        for skill_md in (source_root / "skills").rglob("SKILL.md"):
            meta = frontmatter(scan.read(skill_md) or "")
            if meta.get("name"):
                out.setdefault(meta["name"], set()).update(re.findall(r"[\w-]+", meta.get("targets", "")))
    return out


def check_named_skills(scan: Scan, inv: list[dict], installed: dict[str, set[str]], targets: dict[str, set[str]], retired: dict[str, str]) -> None:
    """An instruction that tells an agent to use a skill the agent does not have is silently ignored."""
    known = set(targets).union(*installed.values()) - set(retired)
    mention = re.compile(r"(?:`|\$|(?<![\w/])/)([a-z0-9]+(?:-[a-z0-9]+)+)(?=`|\b)")
    for agent in inv:
        have = installed.get(agent["id"], set())
        for item in agent["files"]:
            if not item["role"].endswith("instructions"):
                continue
            text = scan.read(Path(item["path"])) or ""
            seen = set()
            for match in mention.finditer(text):
                name = match.group(1)
                if name in seen or name not in known or name in have:
                    continue
                seen.add(name)
                declared = targets.get(name)
                if declared is not None and not any(agent["id"].startswith(t) for t in declared):
                    continue
                severity = "warn" if declared is not None else "info"
                scan.add("skill-not-installed", severity, item["path"], f"names skill {name!r}, which is not installed for {agent['id']}", line=line_of(text, match.start()), agent=agent["id"])


def check_shared_sections(scan: Scan, inv: list[dict]) -> None:
    """A section kept in several hosts' global instructions should say the same thing in each."""
    sections: dict[str, list[tuple[str, str, int]]] = {}
    for agent in inv:
        for item in agent["files"]:
            if item["role"] != "global-instructions":
                continue
            text = scan.read(Path(item["path"])) or ""
            parts = re.split(r"(?m)^(## .+)$", text)
            for i in range(1, len(parts) - 1, 2):
                body = re.sub(r"\s+", " ", parts[i + 1]).strip()
                sections.setdefault(parts[i].strip(), []).append((item["path"], body, line_of(text, text.find(parts[i]))))
    for heading, copies in sections.items():
        paths = list(dict.fromkeys(p for p, _, _ in copies))
        if len(paths) > 1 and len({b for _, b, _ in copies}) > 1:
            scan.add("section-drift", "info", copies[0][0], f"'{heading}' differs between {len(paths)} hosts' global instructions", line=copies[0][2], copies=paths)


def reference_targets(scan: Scan, path: Path):
    text = scan.read(path)
    if text is None:
        return
    for offset, chunk in prose_spans(text):
        for kind, regex in (("code", CODE_SPAN_RE), ("link", LINK_RE)):
            for match in regex.finditer(chunk):
                ref = match.group(1).split("#")[0].strip()
                ref = re.sub(r":\d+(?::\d+)?$", "", ref)
                if looks_like_path(ref):
                    yield line_of(text, offset + match.start()), ref, kind


def foreign_os_path(ref: str) -> bool:
    """A drive-letter path seen on POSIX, or a POSIX absolute path seen on Windows, cannot be checked here."""
    drive = bool(re.match(r"^[A-Za-z]:[\\/]", ref))
    unc = ref.startswith(("//", "\\\\"))
    return drive != (os.name == "nt") and (drive or (ref.startswith("/") and not unc))


def missing_depth(target: Path) -> int:
    """How many path components below the anchor already exist; 0-1 suggests another machine or a removed tree."""
    depth, probe = 0, Path(target.anchor)
    for part in target.parts[1:]:
        probe = probe / part
        if not probe.exists():
            break
        depth += 1
    return depth


def check_references(scan: Scan, files: list[tuple[Path, str, Path | None]], bases: list[Path]) -> None:
    """files: (path, role, project).

    A relative path in a global file or skill usually means the user's current project or an
    output location, so in a skill it is checked only when it points into the skill's own
    shipped directories, and only a Markdown link (a resource the skill links to) is a warning.
    """
    seen = set()
    for path, role, project in files:
        for line, ref, kind in reference_targets(scan, path):
            if foreign_os_path(ref):
                continue
            target = Path(os.path.expanduser(ref.replace("\\", "/")))
            absolute = target.is_absolute()
            if role == "skill" and not absolute and not (path.parent / target.parts[0]).is_dir():
                continue
            candidates = [target] if absolute else [path.parent / target] + ([project / target] if project else []) + [b / target for b in bases]
            if any(c.exists() for c in candidates):
                continue
            key = (str(path), ref)
            if key in seen:
                continue
            seen.add(key)
            note = ""
            if absolute and missing_depth(target) <= 1:
                severity, note = "info", "; its top-level folder is absent here, so it may belong to another machine"
            elif role == "skill":
                severity = "warn" if kind == "link" and not absolute else "info"
            elif absolute or project:
                severity = "warn"
            else:
                severity = "info"
            scan.add("dead-reference", severity, path, f"`{ref}` does not resolve{note}", line=line, role=role)


def load_retired(source_root: Path | None, extra: list[str]) -> dict[str, str]:
    retired = {name: "named on the command line" for name in extra}
    catalog = source_root / "catalog" / "assets.yaml" if source_root else None
    if not catalog or not catalog.is_file():
        return retired
    for raw in catalog.read_text(encoding="utf-8", errors="replace").splitlines():
        ident = re.search(r"\bid:\s*([\w.-]+)", raw)
        status = re.search(r"\bstatus:\s*(\w+)", raw)
        if ident and status and status.group(1) in ("archived", "superseded"):
            retired[ident.group(1)] = f"catalog status {status.group(1)}"
        replaces = re.search(r"\breplaces:\s*\[([^\]]*)\]", raw)
        if ident and replaces:
            for name in re.split(r"[,\s]+", replaces.group(1)):
                if name:
                    retired[name.strip("'\"")] = f"replaced by {ident.group(1)}"
    return retired


def check_retired(scan: Scan, files: list[Path], retired: dict[str, str]) -> None:
    if not retired:
        return
    pattern = re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n in sorted(retired, key=len, reverse=True)) + r")(?![\w-])")
    for path in files:
        if any(part in retired for part in path.parts):
            continue
        text = scan.read(path)
        if text is None:
            continue
        hits: dict[str, int] = {}
        for match in pattern.finditer(text):
            successor = retired[match.group(1)].removeprefix("replaced by ")
            if successor in path.parts:  # the successor naming what it replaced is intended
                continue
            hits.setdefault(match.group(1), line_of(text, match.start()))
        for name, line in hits.items():
            scan.add("retired-name", "warn", path, f"mentions {name!r} ({retired[name]})", line=line)


def project_cwd(project_dir: Path) -> str | None:
    """Recover the working directory a Claude project folder belongs to from its transcripts."""
    for transcript in sorted(project_dir.glob("*.jsonl"))[:5]:
        try:
            with transcript.open(encoding="utf-8", errors="replace") as handle:
                for _, raw in zip(range(50), handle):
                    match = re.search(r'"cwd"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
                    if match:
                        return json.loads('"' + match.group(1) + '"')
        except OSError:
            continue
    return None


def check_claude_memory(scan: Scan, root: Path, index_limit: dict | None) -> list[Path]:
    memory_files: list[Path] = []
    by_base: dict[str, list[str]] = {}
    for memory in sorted(root.glob("*/memory")):
        if not memory.is_dir():
            continue
        files = sorted(p for p in memory.glob("*.md") if p.is_file())
        cwd = project_cwd(memory.parent)
        if not files:
            scan.add("memory-empty", "info", memory, "memory directory has no notes", project_cwd=cwd)
            continue
        memory_files.extend(files)
        if cwd and not Path(cwd).exists():
            scan.add("memory-orphan", "warn", memory, f"its project path {cwd} no longer exists", project_cwd=cwd)
        if cwd:
            by_base.setdefault(re.split(r"[\\/]", cwd.rstrip("\\/"))[-1].lower(), []).append(str(memory))
        index = memory / "MEMORY.md"
        names = {p.name for p in files}
        if not index.is_file():
            scan.add("memory-index", "warn", memory, f"{len(files)} notes but no MEMORY.md index")
        else:
            text = scan.read(index) or ""
            if index_limit:
                lines, size = text.count("\n") + 1, len(text.encode("utf-8"))
                if lines > index_limit["max_lines"] or size > index_limit["max_bytes"]:
                    scan.add("limit", index_limit["severity"], index, f"MEMORY.md is {lines} lines / {size} bytes; {index_limit['note']}")
            linked = {Path(m.group(1)).name for m in LINK_RE.finditer(text)}
            for name in sorted(linked - names):
                scan.add("memory-index", "warn", index, f"index links missing note {name}")
            for name in sorted(names - linked - {"MEMORY.md"}):
                scan.add("memory-index", "info", memory / name, "note is not listed in MEMORY.md")
    for base, dirs in by_base.items():
        if len(dirs) > 1:
            scan.add("memory-split", "warn", dirs[0], f"{len(dirs)} memory directories belong to projects named {base!r}; one project may have moved or have path aliases", dirs=dirs)
    return memory_files


def check_duplicates(scan: Scan, files: list[Path]) -> None:
    paras: list[tuple[Path, int, str]] = []
    for path in files:
        for line, norm in paragraphs(scan.read(path) or ""):
            paras.append((path, line, norm))
    exact: dict[str, tuple[Path, int]] = {}
    reported = set()
    for path, line, norm in paras:
        first = exact.setdefault(norm, (path, line))
        if first[0] != path and (first[0], path) not in reported:
            reported.add((first[0], path))
            scan.add("duplicate", "info", path, f"paragraph repeats {first[0]}:{first[1]}", line=line)
    if len(paras) > 4000:
        return
    shingles = [(p, l, grams(n)) for p, l, n in paras]
    for i, (p1, l1, g1) in enumerate(shingles):
        for p2, l2, g2 in shingles[i + 1 :]:
            if p1 == p2 or (p1, p2) in reported:
                continue
            if min(len(g1), len(g2)) / max(len(g1), len(g2)) < 0.85:
                continue
            if len(g1 & g2) / len(g1 | g2) >= 0.85:
                reported.add((p1, p2))
                scan.add("duplicate", "info", p2, f"paragraph nearly repeats {p1}:{l1}", line=l2)


def check_docs(scan: Scan, projects: list[Path], stale_days: int, today: dt.date) -> list[Path]:
    docs: list[Path] = []
    for project in projects:
        root = project / "docs"
        if root.is_dir():
            docs.extend(sorted(p for p in root.rglob("*.md") if p.is_file()))
    for path in docs:
        text = scan.read(path) or ""
        for regex in DATE_FIELD_RES:
            match = regex.search(text)
            if match:
                try:
                    age = (today - dt.date.fromisoformat(match.group(1))).days
                except ValueError:
                    continue
                if age > stale_days:
                    scan.add("stale-review", "info", path, f"last reviewed {match.group(1)} ({age} days ago)", line=line_of(text, match.start()))
                break
        for offset, chunk in prose_spans(text):
            for match in LINK_RE.finditer(chunk):
                target = match.group(1).split("#")[0]
                if not target or re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                    continue
                if not (path.parent / target).exists():
                    scan.add("dead-link", "warn", path, f"link target {target} does not exist", line=line_of(text, offset + match.start()))
    return docs


# --- main ---


def run(args: argparse.Namespace) -> dict:
    scan = Scan()
    projects = [Path(p).resolve() for p in (args.project or [os.getcwd()])]
    source_root = Path(args.source_root).resolve() if args.source_root else None
    only = set(args.agents.split(",")) if args.agents else None
    adapters = load_adapters(Path(args.adapters) if args.adapters else HERE / "adapters.json", only)
    inv = inventory(scan, adapters, projects)
    check_limits(scan, inv)
    installed = check_skills(scan, inv)
    check_shared_sections(scan, inv)

    instruction_files: list[tuple[Path, str, Path | None]] = []
    for agent in inv:
        for item in agent["files"]:
            if item["role"].endswith("instructions"):
                project = Path(item["project"]) if item.get("project") else None
                instruction_files.append((Path(item["path"]), item["role"], project))
    unique_instr = list(dict.fromkeys(instruction_files))

    skill_files: list[Path] = []
    if source_root and (source_root / "skills").is_dir():
        skill_files = sorted((source_root / "skills").rglob("SKILL.md"))
    else:
        for agent in inv:
            for item in agent["files"]:
                if item["role"] == "skill-root":
                    skill_files.extend(sorted(Path(item["path"]).glob("*/SKILL.md")))
    skill_files = list(dict.fromkeys(skill_files))

    memory_files: list[Path] = []
    for agent, adapter in zip(inv, adapters):
        memory = agent.get("memory")
        if memory and memory["exists"] and memory["kind"] == "claude-auto-memory":
            limit = next((l for l in adapter.get("limits", []) if l["kind"] == "memory_index"), None)
            memory_files.extend(check_claude_memory(scan, Path(memory["root"]), limit))
        elif memory and memory["exists"]:
            memory_files.extend(p for p in Path(memory["root"]).rglob("*.md") if p.is_file())

    bases = [b for b in [source_root, Path.home()] if b]
    check_references(
        scan,
        unique_instr + [(p, "skill", None) for p in skill_files] + [(p, "memory", None) for p in memory_files],
        bases,
    )
    retired = load_retired(source_root, args.retired or [])
    check_named_skills(scan, inv, installed, source_targets(scan, source_root), retired)
    check_retired(scan, [p for p, _, _ in unique_instr] + skill_files + memory_files, retired)
    check_duplicates(scan, [p for p, _, _ in unique_instr] + memory_files)
    docs = check_docs(scan, projects, args.stale_days, dt.date.today())

    order = {"error": 0, "warn": 1, "info": 2}
    scan.findings.sort(key=lambda f: (order.get(f["severity"], 3), f["check"], f.get("path") or ""))
    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "host": {"platform": platform.platform(), "python": platform.python_version()},
        "projects": [str(p) for p in projects],
        "source_root": str(source_root) if source_root else None,
        "agents": inv,
        "scanned": {"instructions": len(unique_instr), "skills": len(skill_files), "memory_notes": len(memory_files), "docs": len(docs)},
        "findings": scan.findings,
    }


def summary(result: dict) -> str:
    lines = []
    for agent in result["agents"]:
        state = "found" if agent["detected"] else "not installed"
        roles: dict[str, int] = {}
        for item in agent["files"]:
            roles[item["role"]] = roles.get(item["role"], 0) + 1
        lines.append(f"{agent['id']:<12} {state:<14} " + ", ".join(f"{k}={v}" for k, v in sorted(roles.items())))
    counts: dict[tuple[str, str], int] = {}
    for f in result["findings"]:
        counts[(f["severity"], f["check"])] = counts.get((f["severity"], f["check"]), 0) + 1
    lines.append("scanned: " + ", ".join(f"{k}={v}" for k, v in result["scanned"].items()))
    lines.extend(f"{sev:<5} {check:<20} {n}" for (sev, check), n in sorted(counts.items(), key=lambda kv: ({"error": 0, "warn": 1}.get(kv[0][0], 2), kv[0][1])))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--project", action="append", help="project root to audit (repeatable; default: current directory)")
    parser.add_argument("--source-root", help="canonical skill source repository: reads skills/**/SKILL.md and, if present, catalog/assets.yaml")
    parser.add_argument("--out", default="context-scan", help="directory for scan.json (default: ./context-scan)")
    parser.add_argument("--agents", help="comma-separated adapter ids to include (default: all)")
    parser.add_argument("--adapters", help="adapter table to use instead of the bundled adapters.json")
    parser.add_argument("--retired", action="append", help="extra retired skill or tool name to look for (repeatable)")
    parser.add_argument("--stale-days", type=int, default=180, help="review age that counts as stale (default: 180)")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    result = run(args)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "scan.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(summary(result))
    print(f"wrote {out / 'scan.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
