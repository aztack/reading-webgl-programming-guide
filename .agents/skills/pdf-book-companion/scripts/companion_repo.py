#!/usr/bin/env python3
"""Manage a Git-backed PDF ebook companion repository: progress, dual-track timeline, cards, labs, and handoff."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

def resolve_am_script(repo: Path, explicit: str | None = None) -> Path:
    if explicit:
        p = Path(explicit).expanduser()
        if p.is_file():
            return p.resolve()
    script_self = Path(__file__).resolve()
    candidates = [
        repo / ".agents" / "skills" / "answer-me-with-html" / "scripts" / "am.mjs",
        script_self.parents[2] / "answer-me-with-html" / "scripts" / "am.mjs",
        script_self.parents[3] / "answer-me-with-html" / "scripts" / "am.mjs",
    ]
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home:
        candidates.append(Path(codex_home).expanduser() / "skills" / "answer-me-with-html" / "scripts" / "am.mjs")
    home = Path.home()
    for rel in [".codex/skills", ".agents/skills", ".claude/skills"]:
        candidates.append(home / rel / "answer-me-with-html" / "scripts" / "am.mjs")
    for cand in candidates:
        if cand.is_file():
            return cand.resolve()
    return candidates[0]

STATUS_LABELS = {
    "unread": "待读",
    "reading": "阅读中",
    "done": "已读完",
    "skipped": "按需跳读",
}

GENRE_LABELS = {
    "fiction": "小说 / 叙事文学",
    "technical": "技术 / 工程 / 架构",
    "nonfiction": "社科 / 商业 / 论述",
    "history": "历史 / 传记",
    "math-science": "数学 / 科学 / 教材",
    "other": "综合读物",
}


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def now_stamp() -> str:
    return datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")


def now_short() -> str:
    return datetime.now().astimezone().strftime("%m-%d %H:%M")


def slugify(text: str, max_len: int = 36) -> str:
    cleaned = re.sub(r"[^\w\u4e00-\u9fff\-]+", "-", text.strip().lower())
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-")
    return cleaned[:max_len].rstrip("-") or "item"


def clean_inline(text: str, max_len: int | None = None) -> str:
    out = re.sub(r"\s+", " ", (text or "")).strip()
    out = out.replace("|", "｜")
    if max_len and len(out) > max_len:
        return out[: max_len - 1].rstrip() + "…"
    return out


def format_page_anchor(pdf_page: int | None, offset: int | None, custom: str | None = None) -> str:
    if custom and custom.strip():
        return custom.strip()
    if not pdf_page:
        return "-"
    if offset is None:
        return f"PDF P.{pdf_page}"
    printed = pdf_page - offset
    if printed >= 1:
        return f"书 P.{printed} (PDF P.{pdf_page})"
    return f"前言 (PDF P.{pdf_page})"


def _read_local_git_identity(repo: Path) -> tuple[str, str]:
    if not (repo / ".git").exists():
        return ("", "")
    base_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_CONFIG_")}
    n = subprocess.run(["git", "config", "--local", "--get", "user.name"], cwd=str(repo), env=base_env, text=True, capture_output=True)
    e = subprocess.run(["git", "config", "--local", "--get", "user.email"], cwd=str(repo), env=base_env, text=True, capture_output=True)
    return (n.stdout.strip() if n.returncode == 0 else "", e.stdout.strip() if e.returncode == 0 else "")


def run_git(repo: Path, args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    local_name, local_email = _read_local_git_identity(repo)
    if local_name:
        env["GIT_AUTHOR_NAME"] = local_name
        env["GIT_COMMITTER_NAME"] = local_name
    if local_email:
        env["GIT_AUTHOR_EMAIL"] = local_email
        env["GIT_COMMITTER_EMAIL"] = local_email
        for k in [k for k in env if k.startswith("GIT_CONFIG_")]:
            env.pop(k, None)
    return subprocess.run(
        ["git", *args],
        cwd=str(repo),
        env=env,
        text=True,
        capture_output=True,
        check=check,
    )


def ensure_git_repo(repo: Path) -> None:
    if not (repo / ".git").exists():
        run_git(repo, ["init"])
    name_proc = run_git(repo, ["config", "--get", "user.name"], check=False)
    if name_proc.returncode != 0 or not name_proc.stdout.strip():
        run_git(repo, ["config", "user.name", "PDF Book Companion"])
    email_proc = run_git(repo, ["config", "--get", "user.email"], check=False)
    if email_proc.returncode != 0 or not email_proc.stdout.strip():
        run_git(repo, ["config", "user.email", "book-companion@local"])


def git_commit_all(repo: Path, message: str) -> str | None:
    ensure_git_repo(repo)
    run_git(repo, ["add", "-A"])
    status = run_git(repo, ["status", "--porcelain"], check=False)
    if not status.stdout.strip():
        head = run_git(repo, ["rev-parse", "--short", "HEAD"], check=False)
        return head.stdout.strip() or None
    run_git(repo, ["commit", "-m", message])
    head = run_git(repo, ["rev-parse", "--short", "HEAD"], check=False)
    return head.stdout.strip() or None


def load_json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_events(repo: Path) -> list[dict[str, Any]]:
    events_file = repo / ".companion" / "events.jsonl"
    if not events_file.is_file():
        return []
    items: list[dict[str, Any]] = []
    for line in events_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            items.append(json.loads(line))
    return items


def save_events(repo: Path, events: list[dict[str, Any]]) -> None:
    events_file = repo / ".companion" / "events.jsonl"
    events_file.parent.mkdir(parents=True, exist_ok=True)
    content = "\n".join(json.dumps(ev, ensure_ascii=False) for ev in events)
    events_file.write_text((content + "\n") if content else "", encoding="utf-8")


def parse_json_arg(raw: str | None) -> Any:
    if not raw:
        return None
    stripped = raw.strip()
    if stripped.startswith(("[", "{")):
        return json.loads(stripped)
    try:
        candidate = Path(stripped).expanduser()
        if candidate.is_file():
            return json.loads(candidate.read_text(encoding="utf-8"))
    except OSError:
        pass
    return json.loads(raw)


def normalize_rel_path(repo: Path, target: str | None) -> str:
    if not target:
        return ""
    p = Path(target).expanduser()
    if p.is_absolute():
        try:
            return str(p.resolve().relative_to(repo.resolve()))
        except ValueError:
            return str(p.resolve())
    return str(p)


def list_labs(repo: Path) -> list[str]:
    labs_dir = repo / "labs"
    if not labs_dir.is_dir():
        return []
    entries: list[str] = []
    for child in sorted(labs_dir.iterdir()):
        if child.name.startswith("."):
            continue
        suffix = "/" if child.is_dir() else ""
        entries.append(f"labs/{child.name}{suffix}")
    return entries


def rebuild_glossary_md(repo: Path, book: dict[str, Any], cards: dict[str, Any]) -> None:
    terms: list[dict[str, Any]] = cards.get("terms", [])
    offset = book.get("page_offset", 0)
    lines = [
        f"# 《{book['title']}》动态概念词典、人物档案与符号表",
        "",
        "> 随阅读进度持续生长；检索时默认结合当前阅读页码启用防剧透保护。",
        "",
    ]
    groups = [
        ("character", "## 人物档案 / 阵营关系 (Cast)"),
        ("concept", "## 核心概念与机制词典 (Concepts)"),
        ("symbol", "## 公式符号与缩写速查 (Symbols)"),
    ]
    any_entry = False
    for kind, heading in groups:
        subset = [t for t in terms if t.get("kind", "concept") == kind]
        if not subset:
            continue
        any_entry = True
        lines.append(heading)
        lines.append("")
        lines.append("| 名称 | 首次出现 | 关系 / 定位 | 核心释义 |")
        lines.append("|---|---|---|---|")
        for item in subset:
            anchor = format_page_anchor(item.get("first_pdf_page"), offset)
            lines.append(
                f"| `{clean_inline(item['name'])}` | {anchor} | "
                f"{clean_inline(item.get('relation', '-'))} | {clean_inline(item.get('summary', ''))} |"
            )
        lines.append("")
    if not any_entry:
        lines.append("_尚无词条记录，阅读过程中遇到关键人物、核心术语或符号时自动沉淀。_")
        lines.append("")
    out_path = repo / "notes" / "glossary-and-cast.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")


def rebuild_timeline_md(
    repo: Path,
    book: dict[str, Any],
    events: list[dict[str, Any]],
    cards: dict[str, Any],
) -> str:
    main_events = [e for e in events if e.get("track") == "mainline"]
    side_events = [e for e in events if e.get("track") == "side"]
    open_qs = [q for q in cards.get("questions", []) if q.get("status") != "resolved"]

    lines = [
        f"# 《{book['title']}》阅读对话双轨时间线",
        "",
        f"- 主线结论数：**{len(main_events)}** | 旁支探索数：**{len(side_events)}** | 待解悬念数：**{len(open_qs)}**",
        f"- 最近更新：{now_iso()}",
        "",
        "## 一、主线认知时间线 (Mainline)",
        "",
    ]
    if main_events:
        for idx, ev in enumerate(main_events, 1):
            visual_part = f" · [图解](../{ev['visual']})" if ev.get("visual") else ""
            lab_part = f" · [代码实验](../{ev['lab']})" if ev.get("lab") else ""
            note_part = f" · [纪要](../{ev['note_path']})" if ev.get("note_path") else ""
            promoted = " *(由旁支晋升)*" if ev.get("retrack_history") else ""
            lines.extend(
                [
                    f"### {idx}. `{ev['id']}` {ev['question']}{promoted}",
                    f"- 时间与位置：{ev.get('timestamp_short', '')} · 章节 `{ev.get('chapter') or '-'}` · {ev.get('pages') or '-'}{note_part}{visual_part}{lab_part}",
                    f"- 核心结论：{ev['conclusion']}",
                    "",
                ]
            )
    else:
        lines.extend(["_暂无主线问答记录。_", ""])

    lines.extend(["## 二、旁路与支线探索 (Side Branches)", ""])
    if side_events:
        lines.append("| 编号 | 分叉自 | 章节/页码 | 支线问题 | 简明结论 | 纪要 |")
        lines.append("|---|---|---|---|---|---|")
        for ev in side_events:
            note_link = f"[查看](../{ev['note_path']})" if ev.get("note_path") else "-"
            lines.append(
                f"| `{ev['id']}` | `{ev.get('fork_from') or 'START'}` | {clean_inline(ev.get('pages') or '-')} | "
                f"{clean_inline(ev['question'], 42)} | {clean_inline(ev['conclusion'], 56)} | {note_link} |"
            )
        lines.append("")
    else:
        lines.extend(["_暂无旁支记录；阅读中随时可自由发散提问，高价值支线可一键晋升为主线。_", ""])

    lines.extend(["## 三、悬念与黑盒问题池 (Open & Resolved Questions)", ""])
    all_qs = cards.get("questions", [])
    if all_qs:
        lines.append("| 编号 | 状态 | 提出位置 | 问题 | 解答 / 闭环位置 |")
        lines.append("|---|---|---|---|---|")
        for q in all_qs:
            st = "已闭环" if q.get("status") == "resolved" else "待揭晓"
            ans = clean_inline(q.get("answer") or "-", 60)
            lines.append(
                f"| `{q['id']}` | {st} | {clean_inline(q.get('raised_anchor') or '-')} | "
                f"{clean_inline(q['question'], 48)} | {ans} |"
            )
        lines.append("")
    else:
        lines.extend(["_暂无悬念问题记录。_", ""])

    md_text = "\n".join(lines)
    out_path = repo / "timeline" / "TIMELINE.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md_text, encoding="utf-8")
    return md_text


def rebuild_readme(
    repo: Path,
    book: dict[str, Any],
    events: list[dict[str, Any]],
    cards: dict[str, Any],
) -> None:
    chapters: list[dict[str, Any]] = book.get("chapters", [])
    done_count = sum(1 for ch in chapters if ch.get("status") == "done")
    cursor = book.get("reading_cursor", {})
    offset = book.get("page_offset", 0)
    cursor_anchor = format_page_anchor(cursor.get("current_pdf_page"), offset)
    main_events = [e for e in events if e.get("track") == "mainline"]
    side_events = [e for e in events if e.get("track") == "side"]
    open_qs = [q for q in cards.get("questions", []) if q.get("status") != "resolved"]
    labs = list_labs(repo)

    overview_visual = book.get("overview_visual") or "map/00-book-overview.html"
    timeline_html = "timeline/timeline.html"

    lines = [
        f"# 《{book['title']}》电子书伴读知识库",
        "",
        f"- 作者：{book.get('author') or '未知'} | 体裁：{GENRE_LABELS.get(book.get('genre', 'other'), book.get('genre', '综合'))}",
        f"- 总页数：{book.get('total_pages') or '-'} PDF 页（印刷页偏移 `offset = {offset}`）",
        f"- 当前游标：章节 `{cursor.get('current_chapter_id') or '-'}` · **{cursor_anchor}**",
        f"- 章节完成度：**{done_count} / {len(chapters)}** | 主线沉淀：**{len(main_events)}** | 旁支探索：**{len(side_events)}** | 待解悬念：**{len(open_qs)}**",
        "",
        "## 核心导航入口",
        "",
        f"- 全书脉络图：[{overview_visual}]({overview_visual})",
        "- 对话双轨时间线（Markdown）：[timeline/TIMELINE.md](timeline/TIMELINE.md)",
        f"- 对话双轨时间线（可视化 HTML）：[{timeline_html}]({timeline_html})",
        "- 动态概念词典与人物档案：[notes/glossary-and-cast.md](notes/glossary-and-cast.md)",
        "- 最新现场恢复快照（Handoff）：[handoffs/LATEST.md](handoffs/LATEST.md)",
        "",
    ]

    if chapters:
        lines.extend(["## 章节阅读进度", "", "| 章节 | 标题 | 页码范围 | 状态 | 核心笔记 |", "|---|---|---|---|---|"])
        for ch in chapters:
            start_lbl = format_page_anchor(ch.get("start_pdf"), offset)
            end_lbl = format_page_anchor(ch.get("end_pdf"), offset) if ch.get("end_pdf") else ""
            span = f"{start_lbl} ~ {end_lbl}" if end_lbl else start_lbl
            st = STATUS_LABELS.get(ch.get("status", "unread"), ch.get("status", "待读"))
            note_rel = ch.get("note_path") or f"notes/chapters/{ch['id']}.md"
            note_cell = f"[笔记]({note_rel})" if (repo / note_rel).is_file() else "-"
            lines.append(f"| `{ch['id']}` | {clean_inline(ch['title'])} | {span} | {st} | {note_cell} |")
        lines.append("")

    if main_events:
        lines.extend(["## 最近主线结论", ""])
        for ev in main_events[-5:]:
            lines.append(f"- **`{ev['id']}` ({ev.get('pages') or '-'})** {ev['question']} → {ev['conclusion']}")
        lines.append("")

    if labs:
        lines.extend(["## 随书代码实验室 (`labs/`)", ""])
        for item in labs:
            lines.append(f"- `{item}`")
        lines.append("")

    (repo / "README.md").write_text("\n".join(lines), encoding="utf-8")


def build_am_timeline_draft(
    book: dict[str, Any],
    events: list[dict[str, Any]],
    cards: dict[str, Any],
) -> str:
    title = clean_inline(book["title"], 28)
    chapters = book.get("chapters", [])
    done_chapters = sum(1 for c in chapters if c.get("status") == "done")
    cursor = book.get("reading_cursor", {})
    offset = book.get("page_offset", 0)
    current_pdf = cursor.get("current_pdf_page") or 0
    total_pages = book.get("total_pages") or 0
    anchor = format_page_anchor(current_pdf if current_pdf > 0 else None, offset)

    main_events = [e for e in events if e.get("track") == "mainline"]
    side_events = [e for e in events if e.get("track") == "side"]
    questions = cards.get("questions", [])
    open_qs = [q for q in questions if q.get("status") != "resolved"]

    lead = f"当前读至 {anchor}，累计沉淀 {len(main_events)} 条主线结论与 {len(side_events)} 条支线探索。"

    lines = [
        "---",
        "template: doc",
        "theme: blueprint",
        "style: off",
        "lang: zh",
        f"title: 《{title}》对话阅读时间线",
        "subtitle: 主线认知演进 · 旁支分叉拓扑 · 对话问答完整归档 · 悬念追踪",
        "file: reading-timeline",
        "---",
        lead,
        "",
        "## A 阅读现场总览与导航门户",
        "```kv cols=2",
        f"* 书名: 《{title}》",
        f"体裁: {GENRE_LABELS.get(book.get('genre', 'other'), '综合')}",
        f"当前位置: {anchor}",
        f"主线 / 旁支: {len(main_events)} 条 / {len(side_events)} 条",
        f"待解悬念: {len(open_qs)} 个",
        "```",
        "",
        f"- 全书脉络总图：[打开 {book.get('overview_visual') or 'map/00-book-overview.html'}](../{book.get('overview_visual') or 'map/00-book-overview.html'})",
        "- 概念词典与人物档案：[打开 notes/glossary-and-cast.md](../notes/glossary-and-cast.md)",
        "- 最新现场恢复快照：[打开 handoffs/LATEST.md](../handoffs/LATEST.md)",
    ]
    if total_pages > 0 or len(chapters) > 0:
        lines.append("")
        lines.append("```limits")
        if len(chapters) > 0:
            lines.append(f"已读章节 | {min(done_chapters, len(chapters))} / {len(chapters)} | 章")
        if total_pages > 0:
            lines.append(f"PDF 页码进度 | {min(current_pdf, total_pages)} / {total_pages} | 页")
        lines.append("```")

    lines.extend(["", "## B 主线与旁支分叉拓扑图"])
    if events:
        lines.append("```flow LR")
        node_names: dict[str, str] = {}
        declared: set[str] = set()

        def node_ref(ev_id: str, title_text: str, sub_text: str = "", highlight: bool = False) -> str:
            safe_title = re.sub(r"[:&\[\](){}]", " ", clean_inline(title_text, 14)).strip()
            ident = node_names.setdefault(ev_id, f"{ev_id} {safe_title}")
            if ev_id not in declared:
                declared.add(ev_id)
                star = "*" if highlight else ""
                if sub_text:
                    clean_sub = re.sub(r"[\[\]{}]", "", clean_inline(sub_text, 18)).strip()
                    return f"{star}[{ident} | {clean_sub}]"
                return f"{star}[{ident}]"
            return f"[{ident}]"

        lines.append("(开卷起点)")
        prev_main_ref = "(开卷起点)"
        for idx, ev in enumerate(main_events):
            is_last = idx == len(main_events) - 1
            cur_ref = node_ref(ev["id"], ev["question"], ev.get("pages") or "主线", highlight=is_last)
            lines.append(f"{prev_main_ref} -> {cur_ref}: 主线")
            prev_main_ref = f"[{node_names[ev['id']]}]"

        known_events = {e["id"]: e for e in events}
        for ev in side_events:
            fork_id = ev.get("fork_from") or ""
            if fork_id in known_events:
                parent_ev = known_events[fork_id]
                parent_ref = node_ref(parent_ev["id"], parent_ev["question"], parent_ev.get("pages") or "")
            else:
                parent_ref = "(开卷起点)"
            side_ref = node_ref(ev["id"], ev["question"], "旁支探索", highlight=False)
            lines.append(f"{parent_ref} --> {side_ref}: 旁支")
        lines.append("```")
    else:
        lines.extend(
            [
                "```callout info 尚无对话分叉",
                "主线推进用实线串联，支线问答用虚线分叉挂接。",
                "```",
            ]
        )

    lines.extend(["", "## C 主线认知演进时间轴"])
    if main_events:
        lines.append("```timeline v")
        for idx, ev in enumerate(main_events):
            prefix = "*" if idx == len(main_events) - 1 else ""
            when_lbl = clean_inline(ev.get("pages") or ev.get("timestamp_short") or ev["id"], 22)
            q_short = clean_inline(f"{ev['id']} {ev['question']}", 36)
            c_short = clean_inline(ev["conclusion"], 80)
            lines.append(f"{prefix}{when_lbl} | {q_short} | {c_short}")
        lines.append("```")
    else:
        lines.extend(
            [
                "```callout info 尚无主线节点",
                "开始章节共读或晋升支线后，主线结论按阅读顺序展示。",
                "```",
            ]
        )

    if events:
        lines.extend(["", "## D 对话问答与核心推演完整归档", ""])
        for ev in events:
            track_tag = "主线沉淀" if ev.get("track") == "mainline" else f"旁支探索（分叉自 {ev.get('fork_from') or 'START'}）"
            lines.append(f"### `{ev['id']}` [{track_tag}] {ev['question']}")
            meta_parts = [f"章节：`{ev.get('chapter') or '-'}`", f"位置：{ev.get('pages') or '-'}"]
            if ev.get("visual"):
                meta_parts.append(f"专题图解：[{ev['visual']}](../{ev['visual']})")
            if ev.get("lab"):
                meta_parts.append(f"随书实验：`{ev['lab']}`")
            if ev.get("note_path"):
                meta_parts.append(f"Markdown纪要：[{ev['note_path']}](../{ev['note_path']})")
            lines.append("- " + " · ".join(meta_parts))
            lines.append(f"- **核心结论**：{ev['conclusion']}")
            if ev.get("detail"):
                lines.append("")
                lines.append(ev["detail"].strip())
            lines.append("")

    lines.extend(["", "## E 全量结论与悬念检索表", ""])
    if events or questions:
        lines.append("| 编号 | 轨道状态 | 章节与页码 | 问题或悬念 | 核心结论与产物 |")
        lines.append("|---|---|---|---|---|")
        for ev in events:
            badge = "ok 主线沉淀" if ev.get("track") == "mainline" else "no 旁支归档"
            extras: list[str] = []
            if ev.get("visual"):
                extras.append(f"[图解](../{ev['visual']})")
            if ev.get("lab"):
                extras.append(f"`{ev['lab']}`")
            extra_str = (" · " + " ".join(extras)) if extras else ""
            lines.append(
                f"| `{ev['id']}` | {badge} | {clean_inline(ev.get('pages') or '-', 24)} | "
                f"{clean_inline(ev['question'], 48)} | {clean_inline(ev['conclusion'])}{extra_str} |"
            )
        for q in questions:
            badge = "ok 悬念已解" if q.get("status") == "resolved" else "warn 待解悬念"
            ans = clean_inline(q.get("answer") or "等待后续章节揭晓")
            lines.append(
                f"| `{q['id']}` | {badge} | {clean_inline(q.get('raised_anchor') or '-', 24)} | "
                f"{clean_inline(q['question'])} | {ans} |"
            )
        lines.append("")
        lines.append("{table sort filter}")
    else:
        lines.append("暂无问答与悬念记录。")

    return "\n".join(lines) + "\n"


def write_event_note(repo: Path, ev: dict[str, Any]) -> str:
    folder = "mainline" if ev["track"] == "mainline" else "side-branches"
    rel_path = f"notes/{folder}/{ev['id']}-{slugify(ev['question'])}.md"
    full_path = repo / rel_path
    full_path.parent.mkdir(parents=True, exist_ok=True)

    track_label = "主线沉淀 (Mainline)" if ev["track"] == "mainline" else "旁支探索 (Side Branch)"
    lines = [
        f"# `{ev['id']}` {ev['question']}",
        "",
        f"- 轨道：{track_label}",
        f"- 时间：{ev['timestamp']}",
        f"- 章节：`{ev.get('chapter') or '-'}`",
        f"- 页码锚点：{ev.get('pages') or '-'}",
    ]
    if ev.get("fork_from"):
        lines.append(f"- 分叉自节点：`{ev['fork_from']}`")
    if ev.get("visual"):
        lines.append(f"- 关联图解：[{ev['visual']}](../../{ev['visual']})")
    if ev.get("lab"):
        lines.append(f"- 关联代码实验：[{ev['lab']}](../../{ev['lab']})")
    if ev.get("tags"):
        tags_fmt = ", ".join(f"`{t}`" for t in ev["tags"])
        lines.append(f"- 标签：{tags_fmt}")
    lines.extend(["", "## 核心结论", "", ev["conclusion"], ""])
    if ev.get("detail"):
        lines.extend(["## 展开纪要与原文依据", "", ev["detail"], ""])
    if ev.get("retrack_history"):
        lines.extend(["## 轨道变更记录", ""])
        for item in ev["retrack_history"]:
            lines.append(f"- {item['at']}: `{item['from']}` → `{item['to']}` ({item.get('reason') or '手动调整'})")
        lines.append("")
    full_path.write_text("\n".join(lines), encoding="utf-8")
    return rel_path


def build_handoff_markdown(
    repo: Path,
    book: dict[str, Any],
    events: list[dict[str, Any]],
    cards: dict[str, Any],
    summary: str = "",
    next_step: str = "",
    active_lab: str = "",
) -> str:
    offset = book.get("page_offset", 0)
    cursor = book.get("reading_cursor", {})
    cursor_anchor = format_page_anchor(cursor.get("current_pdf_page"), offset)
    chapters = book.get("chapters", [])
    done_chs = [c for c in chapters if c.get("status") == "done"]
    reading_chs = [c for c in chapters if c.get("status") == "reading"]
    main_events = [e for e in events if e.get("track") == "mainline"]
    side_events = [e for e in events if e.get("track") == "side"]
    open_qs = [q for q in cards.get("questions", []) if q.get("status") != "resolved"]
    labs = list_labs(repo)
    abs_repo = str(repo.resolve())
    latest_handoff_abs = str((repo / "handoffs" / "LATEST.md").resolve())

    reading_note = f"（当前正在读：`{reading_chs[0]['id']} {reading_chs[0]['title']}`）" if reading_chs else ""
    lines = [
        f"# Handoff 现场快照：《{book['title']}》",
        "",
        f"- 保存时间：{now_iso()}",
        f"- 伴读仓库路径：`{abs_repo}`",
        f"- 原书 PDF 路径：`{book.get('pdf_path') or '-'}`",
        f"- 页码偏移：`page_offset = {offset}` (`书页码 = PDF页码 - {offset}`)",
        f"- 当前阅读游标：章节 `{cursor.get('current_chapter_id') or '-'}` · **{cursor_anchor}**",
        f"- 章节进度：已读 **{len(done_chs)}/{len(chapters)}** 章{reading_note}",
        "",
    ]
    if summary:
        lines.extend(["## 本轮共读摘要", "", summary.strip(), ""])

    lines.extend(["## 已沉淀关键主线结论（最近 8 条）", ""])
    if main_events:
        for ev in main_events[-8:]:
            vis = f" | 图解 `{ev['visual']}`" if ev.get("visual") else ""
            lab = f" | 实验 `{ev['lab']}`" if ev.get("lab") else ""
            lines.append(f"- **`{ev['id']}` [{ev.get('pages') or '-'}]** {ev['question']} → {ev['conclusion']}{vis}{lab}")
    else:
        lines.append("- 暂无主线结论记录。")
    lines.append("")

    lines.extend(["## 未闭合悬念与黑盒问题池 (Open Questions)", ""])
    if open_qs:
        for q in open_qs:
            lines.append(f"- **`{q['id']}` [{q.get('raised_anchor') or '-'}]** {q['question']}")
    else:
        lines.append("- 当前无挂起悬念。")
    lines.append("")

    lines.extend(["## 近期旁支探索（防止重复查证）", ""])
    if side_events:
        for ev in side_events[-5:]:
            lines.append(f"- **`{ev['id']}`** {ev['question']} → {ev['conclusion']}")
    else:
        lines.append("- 暂无旁支记录。")
    lines.append("")

    lines.extend(["## 随书代码实验室 (`labs/`) 状态", ""])
    if active_lab:
        lines.append(f"- 当前活跃实验：{active_lab}")
    if labs:
        for item in labs:
            lines.append(f"- `{item}`")
    elif not active_lab:
        lines.append("- 尚未创建随书代码实验。")
    lines.append("")

    default_next = f"从 `{cursor.get('current_chapter_id') or '下一节'}`（{cursor_anchor}）继续往后共读，并留意未闭合问题池。"
    lines.extend(
        [
            "## 下一轮建议切入点 (Next Step)",
            "",
            next_step.strip() if next_step else default_next,
            "",
            "## 新开对话一键续读指令（直接复制发送）",
            "",
            "```text",
            f"使用 $pdf-book-companion 恢复《{book['title']}》阅读现场：",
            f"伴读仓库：{abs_repo}",
            f"请先读取 {latest_handoff_abs} 或执行 status 恢复上下文，然后带我继续往下读。",
            "```",
            "",
        ]
    )
    return "\n".join(lines)


def cmd_init(args: argparse.Namespace) -> int:
    repo = Path(args.repo).expanduser().resolve()
    for sub in [
        ".companion",
        "map/chapters",
        "notes/chapters",
        "notes/mainline",
        "notes/side-branches",
        "timeline",
        "labs",
        "handoffs",
    ]:
        (repo / sub).mkdir(parents=True, exist_ok=True)

    gitignore = repo / ".gitignore"
    ignore_lines = [
        "__pycache__/",
        "*.py[cod]",
        ".DS_Store",
        "node_modules/",
        ".venv/",
        "target/",
        ".tmp/",
    ]
    if not args.track_pdf:
        ignore_lines.append("source/*.pdf")
    if not gitignore.exists():
        gitignore.write_text("\n".join(ignore_lines) + "\n", encoding="utf-8")

    chapters_raw = parse_json_arg(args.chapters_json) or []
    chapters: list[dict[str, Any]] = []
    for idx, item in enumerate(chapters_raw, 1):
        ch_id = item.get("id") or f"ch{idx:02d}"
        chapters.append(
            {
                "id": ch_id,
                "title": item["title"],
                "start_pdf": item.get("start_pdf"),
                "end_pdf": item.get("end_pdf"),
                "status": item.get("status", "unread"),
                "note_path": f"notes/chapters/{ch_id}.md",
            }
        )

    book_file = repo / ".companion" / "book.json"
    existing = load_json(book_file, {})
    pdf_resolved = str(Path(args.pdf).expanduser().resolve()) if args.pdf else existing.get("pdf_path", "")
    book = {
        "title": args.title or existing.get("title") or "未命名书籍",
        "author": args.author if args.author is not None else existing.get("author", ""),
        "genre": args.genre or existing.get("genre", "other"),
        "pdf_path": pdf_resolved,
        "total_pages": args.total_pages if args.total_pages is not None else existing.get("total_pages", 0),
        "page_offset": args.page_offset if args.page_offset is not None else existing.get("page_offset", 0),
        "overview_visual": normalize_rel_path(repo, args.overview_visual)
        or existing.get("overview_visual", "map/00-book-overview.html"),
        "created_at": existing.get("created_at") or now_iso(),
        "updated_at": now_iso(),
        "reading_cursor": existing.get(
            "reading_cursor",
            {
                "current_chapter_id": chapters[0]["id"] if chapters else "",
                "current_pdf_page": chapters[0].get("start_pdf") if chapters else 1,
            },
        ),
        "chapters": chapters if chapters else existing.get("chapters", []),
    }
    save_json(book_file, book)

    cards_file = repo / ".companion" / "cards.json"
    cards = load_json(cards_file, {"terms": [], "questions": [], "checkpoints": []})
    save_json(cards_file, cards)

    events = load_events(repo)
    if not (repo / ".companion" / "events.jsonl").exists():
        save_events(repo, events)

    rebuild_glossary_md(repo, book, cards)
    rebuild_timeline_md(repo, book, events, cards)
    rebuild_readme(repo, book, events, cards)

    latest_handoff = repo / "handoffs" / "LATEST.md"
    if not latest_handoff.exists():
        latest_handoff.write_text(
            build_handoff_markdown(repo, book, events, cards, summary="初始化电子书伴读仓库。"),
            encoding="utf-8",
        )

    ensure_git_repo(repo)
    commit_sha = None
    if args.commit:
        commit_sha = git_commit_all(repo, f"chore(init): 初始化《{book['title']}》伴读仓库")

    print(
        json.dumps(
            {
                "ok": True,
                "repo": str(repo),
                "title": book["title"],
                "chapters": len(book["chapters"]),
                "commit": commit_sha,
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_chapter(args: argparse.Namespace) -> int:
    repo = Path(args.repo).expanduser().resolve()
    book_file = repo / ".companion" / "book.json"
    book = load_json(book_file, None)
    if not book:
        sys.stderr.write(f"Not initialized: {book_file}\n")
        return 1

    chapters: list[dict[str, Any]] = book.setdefault("chapters", [])
    if args.add_json:
        raw_list = parse_json_arg(args.add_json)
        for idx, item in enumerate(raw_list, len(chapters) + 1):
            cid = item.get("id") or f"ch{idx:02d}"
            existing = next((c for c in chapters if c["id"] == cid), None)
            entry = {
                "id": cid,
                "title": item["title"],
                "start_pdf": item.get("start_pdf"),
                "end_pdf": item.get("end_pdf"),
                "status": item.get("status", "unread"),
                "note_path": f"notes/chapters/{cid}.md",
            }
            if existing:
                existing.update(entry)
            else:
                chapters.append(entry)

    if args.id:
        target_ch = next((c for c in chapters if c["id"] == args.id), None)
        if not target_ch:
            target_ch = {
                "id": args.id,
                "title": args.title or args.id,
                "start_pdf": args.start_pdf,
                "end_pdf": args.end_pdf,
                "status": args.status or "reading",
                "note_path": f"notes/chapters/{args.id}.md",
            }
            chapters.append(target_ch)
        else:
            if args.title:
                target_ch["title"] = args.title
            if args.start_pdf is not None:
                target_ch["start_pdf"] = args.start_pdf
            if args.end_pdf is not None:
                target_ch["end_pdf"] = args.end_pdf
            if args.status:
                target_ch["status"] = args.status

        book.setdefault("reading_cursor", {})["current_chapter_id"] = target_ch["id"]
        if args.current_pdf_page is not None:
            book["reading_cursor"]["current_pdf_page"] = args.current_pdf_page
        elif target_ch.get("start_pdf") and not book["reading_cursor"].get("current_pdf_page"):
            book["reading_cursor"]["current_pdf_page"] = target_ch["start_pdf"]

        if args.summary:
            note_rel = target_ch.get("note_path") or f"notes/chapters/{target_ch['id']}.md"
            note_path = repo / note_rel
            note_path.parent.mkdir(parents=True, exist_ok=True)
            vis_rel = normalize_rel_path(repo, args.visual)
            offset = book.get("page_offset", 0)
            span = format_page_anchor(target_ch.get("start_pdf"), offset)
            header = (
                f"# `{target_ch['id']}` {target_ch['title']}\n\n"
                f"- 起始位置：{span}\n"
                f"- 状态：{STATUS_LABELS.get(target_ch['status'], target_ch['status'])}\n"
            )
            if vis_rel:
                header += f"- 章节图解：[{vis_rel}](../../{vis_rel})\n"
            if note_path.exists():
                prev = note_path.read_text(encoding="utf-8").rstrip()
                note_path.write_text(
                    f"{prev}\n\n## 阶段小结 ({now_short()})\n\n{args.summary.strip()}\n",
                    encoding="utf-8",
                )
            else:
                note_path.write_text(
                    f"{header}\n## 核心脉络与结论\n\n{args.summary.strip()}\n",
                    encoding="utf-8",
                )

    if args.current_pdf_page is not None:
        book.setdefault("reading_cursor", {})["current_pdf_page"] = args.current_pdf_page

    book["updated_at"] = now_iso()
    save_json(book_file, book)
    events = load_events(repo)
    cards = load_json(repo / ".companion" / "cards.json", {"terms": [], "questions": [], "checkpoints": []})
    rebuild_readme(repo, book, events, cards)

    commit_sha = None
    if args.commit:
        label = f"{args.id or 'chapters'} -> {args.status or 'updated'}"
        commit_sha = git_commit_all(repo, f"docs(progress): 更新章节进度 ({label})")

    print(
        json.dumps(
            {
                "ok": True,
                "cursor": book.get("reading_cursor"),
                "chapters_total": len(chapters),
                "commit": commit_sha,
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_log(args: argparse.Namespace) -> int:
    repo = Path(args.repo).expanduser().resolve()
    book_file = repo / ".companion" / "book.json"
    book = load_json(book_file, None)
    if not book:
        sys.stderr.write(f"Not initialized: {book_file}\n")
        return 1

    events = load_events(repo)
    cards = load_json(repo / ".companion" / "cards.json", {"terms": [], "questions": [], "checkpoints": []})
    next_num = len(events) + 1
    ev_id = f"E{next_num:04d}"

    fork_from = args.parent_id or ""
    if not fork_from and args.track == "side":
        main_ids = [e["id"] for e in events if e.get("track") == "mainline"]
        fork_from = main_ids[-1] if main_ids else "START"

    offset = book.get("page_offset", 0)
    pages_str = format_page_anchor(args.pdf_page, offset, args.pages)
    detail_text = args.detail or ""
    if args.detail_file:
        detail_text = Path(args.detail_file).expanduser().read_text(encoding="utf-8")

    cursor = book.setdefault("reading_cursor", {})
    chapter_id = args.chapter or cursor.get("current_chapter_id") or ""
    if args.chapter:
        cursor["current_chapter_id"] = args.chapter
    if args.pdf_page is not None:
        cursor["current_pdf_page"] = args.pdf_page

    ev: dict[str, Any] = {
        "id": ev_id,
        "timestamp": now_iso(),
        "timestamp_short": now_short(),
        "track": args.track,
        "fork_from": fork_from,
        "chapter": chapter_id,
        "pdf_page": args.pdf_page,
        "pages": pages_str,
        "question": args.question.strip(),
        "conclusion": args.conclusion.strip(),
        "detail": detail_text.strip(),
        "visual": normalize_rel_path(repo, args.visual),
        "lab": normalize_rel_path(repo, args.lab),
        "tags": [t.strip() for t in (args.tags or "").split(",") if t.strip()],
        "retrack_history": [],
    }
    ev["note_path"] = write_event_note(repo, ev)
    events.append(ev)
    save_events(repo, events)

    book["updated_at"] = now_iso()
    save_json(book_file, book)
    rebuild_timeline_md(repo, book, events, cards)
    rebuild_readme(repo, book, events, cards)

    commit_sha = None
    if args.commit:
        scope = "mainline" if args.track == "mainline" else "side"
        commit_sha = git_commit_all(repo, f"docs({scope}): {ev_id} {clean_inline(ev['question'], 36)}")

    print(
        json.dumps(
            {
                "ok": True,
                "id": ev_id,
                "track": ev["track"],
                "fork_from": ev["fork_from"],
                "note_path": ev["note_path"],
                "commit": commit_sha,
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_retrack(args: argparse.Namespace) -> int:
    repo = Path(args.repo).expanduser().resolve()
    book = load_json(repo / ".companion" / "book.json", None)
    if not book:
        sys.stderr.write("Companion repo not initialized.\n")
        return 1
    events = load_events(repo)
    cards = load_json(repo / ".companion" / "cards.json", {"terms": [], "questions": [], "checkpoints": []})

    target = next((e for e in events if e["id"] == args.id), None)
    if not target:
        sys.stderr.write(f"Event {args.id} not found.\n")
        return 1

    old_track = target["track"]
    if old_track == args.track:
        print(json.dumps({"ok": True, "id": args.id, "track": args.track, "changed": False}, ensure_ascii=False))
        return 0

    old_note = repo / target["note_path"] if target.get("note_path") else None
    target["track"] = args.track
    target.setdefault("retrack_history", []).append(
        {"at": now_iso(), "from": old_track, "to": args.track, "reason": args.reason or ""}
    )
    if args.track == "side" and not target.get("fork_from"):
        prior_main = [e["id"] for e in events if e["id"] < target["id"] and e.get("track") == "mainline"]
        target["fork_from"] = prior_main[-1] if prior_main else "START"

    new_rel = write_event_note(repo, target)
    if old_note and old_note.is_file() and old_note.resolve() != (repo / new_rel).resolve():
        old_note.unlink()
    target["note_path"] = new_rel

    save_events(repo, events)
    rebuild_timeline_md(repo, book, events, cards)
    rebuild_readme(repo, book, events, cards)

    commit_sha = None
    if args.commit:
        label = "晋升为主线" if args.track == "mainline" else "移至旁支"
        commit_sha = git_commit_all(repo, f"refactor(timeline): 将 {args.id} {label}")

    print(
        json.dumps(
            {
                "ok": True,
                "id": args.id,
                "from": old_track,
                "to": args.track,
                "note_path": new_rel,
                "commit": commit_sha,
            },
            ensure_ascii=False,
        )
    )
    return 0


def cmd_card(args: argparse.Namespace) -> int:
    repo = Path(args.repo).expanduser().resolve()
    book = load_json(repo / ".companion" / "book.json", None)
    if not book:
        sys.stderr.write("Companion repo not initialized.\n")
        return 1
    cards_file = repo / ".companion" / "cards.json"
    cards = load_json(cards_file, {"terms": [], "questions": [], "checkpoints": []})
    events = load_events(repo)
    offset = book.get("page_offset", 0)

    result: dict[str, Any] = {"ok": True, "action": args.action}

    if args.action == "add-term":
        if not args.name or not args.summary:
            sys.stderr.write("--name and --summary are required for add-term\n")
            return 1
        terms = cards.setdefault("terms", [])
        existing = next((t for t in terms if t["name"] == args.name), None)
        entry = {
            "name": args.name.strip(),
            "kind": args.kind or "concept",
            "summary": args.summary.strip(),
            "relation": (args.relation or "").strip(),
            "first_pdf_page": args.pdf_page,
            "chapter": args.chapter or "",
            "updated_at": now_iso(),
        }
        if existing:
            if existing.get("first_pdf_page") and entry["first_pdf_page"] is None:
                entry["first_pdf_page"] = existing["first_pdf_page"]
            existing.update(entry)
        else:
            terms.append(entry)
        save_json(cards_file, cards)
        rebuild_glossary_md(repo, book, cards)
        result["term"] = entry["name"]

    elif args.action == "list-terms":
        max_page = args.max_pdf_page
        if args.spoiler_safe and max_page is None:
            max_page = book.get("reading_cursor", {}).get("current_pdf_page")
        terms = cards.get("terms", [])
        if max_page is not None:
            terms = [
                t for t in terms if t.get("first_pdf_page") is None or int(t["first_pdf_page"]) <= int(max_page)
            ]
        result["spoiler_max_pdf_page"] = max_page
        result["terms"] = terms
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    elif args.action == "add-question":
        if not args.question:
            sys.stderr.write("--question is required for add-question\n")
            return 1
        qs = cards.setdefault("questions", [])
        qid = f"Q{len(qs) + 1:03d}"
        q_entry = {
            "id": qid,
            "question": args.question.strip(),
            "status": "open",
            "chapter": args.chapter or book.get("reading_cursor", {}).get("current_chapter_id", ""),
            "raised_pdf_page": args.pdf_page,
            "raised_anchor": format_page_anchor(args.pdf_page, offset),
            "created_at": now_iso(),
            "answer": "",
        }
        qs.append(q_entry)
        save_json(cards_file, cards)
        rebuild_timeline_md(repo, book, events, cards)
        rebuild_readme(repo, book, events, cards)
        result["id"] = qid

    elif args.action == "resolve-question":
        if not args.qid or not args.answer:
            sys.stderr.write("--qid and --answer are required for resolve-question\n")
            return 1
        qs = cards.setdefault("questions", [])
        target_q = next((q for q in qs if q["id"] == args.qid), None)
        if not target_q:
            sys.stderr.write(f"Question {args.qid} not found\n")
            return 1
        target_q["status"] = "resolved"
        target_q["answer"] = args.answer.strip()
        target_q["resolved_pdf_page"] = args.pdf_page
        target_q["resolved_anchor"] = format_page_anchor(args.pdf_page, offset)
        target_q["resolved_at"] = now_iso()
        save_json(cards_file, cards)
        rebuild_timeline_md(repo, book, events, cards)
        rebuild_readme(repo, book, events, cards)
        result["id"] = args.qid

    elif args.action == "add-checkpoint":
        cps = cards.setdefault("checkpoints", [])
        cp_id = f"CP{len(cps) + 1:03d}"
        cps.append(
            {
                "id": cp_id,
                "chapter": args.chapter or book.get("reading_cursor", {}).get("current_chapter_id", ""),
                "prompt": (args.question or "").strip(),
                "takeaway": (args.summary or args.answer or "").strip(),
                "mastery": args.mastery or "solid",
                "created_at": now_iso(),
            }
        )
        save_json(cards_file, cards)
        result["id"] = cp_id

    if args.commit:
        result["commit"] = git_commit_all(repo, f"docs(cards): 更新知识卡片 ({args.action})")
    print(json.dumps(result, ensure_ascii=False))
    return 0


def cmd_timeline(args: argparse.Namespace) -> int:
    repo = Path(args.repo).expanduser().resolve()
    book = load_json(repo / ".companion" / "book.json", None)
    if not book:
        sys.stderr.write("Companion repo not initialized.\n")
        return 1
    events = load_events(repo)
    cards = load_json(repo / ".companion" / "cards.json", {"terms": [], "questions": [], "checkpoints": []})
    md_text = rebuild_timeline_md(repo, book, events, cards)
    rebuild_readme(repo, book, events, cards)

    draft_text = build_am_timeline_draft(book, events, cards)
    if args.render_html:
        am_script = resolve_am_script(repo, args.am_script)
        if not am_script.is_file():
            sys.stderr.write(f"am.mjs not found at {am_script}\n")
            return 1
        node_bin = shutil.which("node")
        if not node_bin:
            sys.stderr.write("node binary not found in PATH\n")
            return 1
        out_html = Path(args.render_html).expanduser()
        if not out_html.is_absolute():
            out_html = (repo / out_html).resolve()
        proc = subprocess.run(
            [node_bin, str(am_script), "render", "-", "-o", str(out_html), "--no-open"],
            input=draft_text,
            text=True,
            capture_output=True,
        )
        if proc.returncode != 0:
            sys.stderr.write(proc.stdout + "\n" + proc.stderr)
            return proc.returncode
        if args.commit:
            git_commit_all(repo, "docs(timeline): 刷新对话双轨时间线视图")
        print(proc.stdout.strip())
        return 0

    if args.format == "json":
        output = json.dumps({"book": book, "events": events, "cards": cards}, ensure_ascii=False, indent=2)
    elif args.format == "am-draft":
        output = draft_text
    else:
        output = md_text

    if args.out:
        out_path = Path(args.out).expanduser().resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(str(out_path))
    else:
        print(output)
    return 0


def cmd_handoff(args: argparse.Namespace) -> int:
    repo = Path(args.repo).expanduser().resolve()
    book = load_json(repo / ".companion" / "book.json", None)
    if not book:
        sys.stderr.write(f"Companion repo not initialized at {repo}\n")
        return 1
    events = load_events(repo)
    cards = load_json(repo / ".companion" / "cards.json", {"terms": [], "questions": [], "checkpoints": []})

    if args.mode == "save":
        md = build_handoff_markdown(
            repo,
            book,
            events,
            cards,
            summary=args.summary or "",
            next_step=args.next_step or "",
            active_lab=args.active_lab or "",
        )
        stamp_name = f"{now_stamp()}-{slugify(book['title'], 20)}.md"
        snap_path = repo / "handoffs" / stamp_name
        latest_path = repo / "handoffs" / "LATEST.md"
        snap_path.write_text(md, encoding="utf-8")
        latest_path.write_text(md, encoding="utf-8")
        rebuild_timeline_md(repo, book, events, cards)
        rebuild_readme(repo, book, events, cards)

        commit_sha = None
        if not args.no_commit:
            cursor_lbl = format_page_anchor(
                book.get("reading_cursor", {}).get("current_pdf_page"),
                book.get("page_offset", 0),
            )
            commit_sha = git_commit_all(repo, f"chore(handoff): 保存阅读现场 @ {cursor_lbl}")

        print(
            json.dumps(
                {
                    "ok": True,
                    "snapshot": str(snap_path),
                    "latest": str(latest_path),
                    "commit": commit_sha,
                    "resume_prompt": (
                        f"使用 $pdf-book-companion 恢复《{book['title']}》阅读现场："
                        f"伴读仓库 {repo} ，请先读取 {latest_path} 后继续共读。"
                    ),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    head = run_git(repo, ["rev-parse", "--short", "HEAD"], check=False).stdout.strip()
    dirty = bool(run_git(repo, ["status", "--porcelain"], check=False).stdout.strip())
    chapters = book.get("chapters", [])
    main_events = [e for e in events if e.get("track") == "mainline"]
    side_events = [e for e in events if e.get("track") == "side"]
    open_qs = [q for q in cards.get("questions", []) if q.get("status") != "resolved"]

    payload = {
        "ok": True,
        "repo": str(repo),
        "git": {"head": head, "dirty": dirty},
        "book": {
            "title": book["title"],
            "author": book.get("author", ""),
            "genre": book.get("genre", "other"),
            "pdf_path": book.get("pdf_path", ""),
            "total_pages": book.get("total_pages", 0),
            "page_offset": book.get("page_offset", 0),
            "overview_visual": str((repo / book.get("overview_visual", "map/00-book-overview.html")).resolve()),
        },
        "reading_cursor": {
            **book.get("reading_cursor", {}),
            "anchor": format_page_anchor(
                book.get("reading_cursor", {}).get("current_pdf_page"),
                book.get("page_offset", 0),
            ),
        },
        "progress": {
            "chapters_done": sum(1 for c in chapters if c.get("status") == "done"),
            "chapters_total": len(chapters),
            "mainline_count": len(main_events),
            "side_branch_count": len(side_events),
            "open_questions_count": len(open_qs),
        },
        "recent_mainline": main_events[-5:],
        "recent_side_branches": side_events[-3:],
        "open_questions": open_qs,
        "labs": list_labs(repo),
        "latest_handoff": str((repo / "handoffs" / "LATEST.md").resolve()),
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        latest_path = repo / "handoffs" / "LATEST.md"
        if latest_path.is_file():
            print(latest_path.read_text(encoding="utf-8"))
        else:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="PDF Book Companion Git repository manager.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Initialize or refresh a companion Git repository")
    p_init.add_argument("--repo", required=True)
    p_init.add_argument("--title", required=True)
    p_init.add_argument("--pdf", default="")
    p_init.add_argument("--author", default=None)
    p_init.add_argument("--genre", default="other", choices=list(GENRE_LABELS.keys()))
    p_init.add_argument("--total-pages", type=int, default=None)
    p_init.add_argument("--page-offset", type=int, default=None)
    p_init.add_argument("--overview-visual", default="")
    p_init.add_argument("--chapters-json", default="")
    p_init.add_argument("--track-pdf", action="store_true")
    p_init.add_argument("--commit", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_ch = sub.add_parser("chapter", help="Add/update chapters and reading cursor")
    p_ch.add_argument("--repo", required=True)
    p_ch.add_argument("--add-json", default="")
    p_ch.add_argument("--id", default="")
    p_ch.add_argument("--title", default="")
    p_ch.add_argument("--start-pdf", type=int, default=None)
    p_ch.add_argument("--end-pdf", type=int, default=None)
    p_ch.add_argument("--status", choices=list(STATUS_LABELS.keys()), default=None)
    p_ch.add_argument("--current-pdf-page", type=int, default=None)
    p_ch.add_argument("--summary", default="")
    p_ch.add_argument("--visual", default="")
    p_ch.add_argument("--commit", action="store_true")
    p_ch.set_defaults(func=cmd_chapter)

    p_log = sub.add_parser("log", help="Record a mainline or side-branch Q&A event")
    p_log.add_argument("--repo", required=True)
    p_log.add_argument("--track", required=True, choices=["mainline", "side"])
    p_log.add_argument("--question", required=True)
    p_log.add_argument("--conclusion", required=True)
    p_log.add_argument("--parent-id", default="")
    p_log.add_argument("--chapter", default="")
    p_log.add_argument("--pdf-page", type=int, default=None)
    p_log.add_argument("--pages", default="")
    p_log.add_argument("--detail", default="")
    p_log.add_argument("--detail-file", default="")
    p_log.add_argument("--visual", default="")
    p_log.add_argument("--lab", default="")
    p_log.add_argument("--tags", default="")
    p_log.add_argument("--commit", action="store_true")
    p_log.set_defaults(func=cmd_log)

    p_retrack = sub.add_parser("retrack", help="Promote side-branch to mainline or demote mainline to side")
    p_retrack.add_argument("--repo", required=True)
    p_retrack.add_argument("--id", required=True)
    p_retrack.add_argument("--track", required=True, choices=["mainline", "side"])
    p_retrack.add_argument("--reason", default="")
    p_retrack.add_argument("--commit", action="store_true")
    p_retrack.set_defaults(func=cmd_retrack)

    p_card = sub.add_parser("card", help="Manage glossary/cast terms, open questions, and checkpoints")
    p_card.add_argument("--repo", required=True)
    p_card.add_argument(
        "--action",
        required=True,
        choices=["add-term", "list-terms", "add-question", "resolve-question", "add-checkpoint"],
    )
    p_card.add_argument("--name", default="")
    p_card.add_argument("--kind", choices=["concept", "character", "symbol"], default="concept")
    p_card.add_argument("--summary", default="")
    p_card.add_argument("--relation", default="")
    p_card.add_argument("--question", default="")
    p_card.add_argument("--qid", default="")
    p_card.add_argument("--answer", default="")
    p_card.add_argument("--mastery", choices=["solid", "review"], default="solid")
    p_card.add_argument("--chapter", default="")
    p_card.add_argument("--pdf-page", type=int, default=None)
    p_card.add_argument("--max-pdf-page", type=int, default=None)
    p_card.add_argument("--spoiler-safe", action="store_true")
    p_card.add_argument("--commit", action="store_true")
    p_card.set_defaults(func=cmd_card)

    p_tl = sub.add_parser("timeline", help="Export or render the dual-track dialogue timeline")
    p_tl.add_argument("--repo", required=True)
    p_tl.add_argument("--format", choices=["md", "json", "am-draft"], default="md")
    p_tl.add_argument("--out", default="")
    p_tl.add_argument("--render-html", default="")
    p_tl.add_argument("--am-script", default="")
    p_tl.add_argument("--commit", action="store_true")
    p_tl.set_defaults(func=cmd_timeline)

    p_ho = sub.add_parser("handoff", help="Save reading state snapshot or resume from latest handoff")
    p_ho.add_argument("mode", choices=["save", "resume"])
    p_ho.add_argument("--repo", required=True)
    p_ho.add_argument("--summary", default="")
    p_ho.add_argument("--next-step", default="")
    p_ho.add_argument("--active-lab", default="")
    p_ho.add_argument("--no-commit", action="store_true")
    p_ho.add_argument("--json", action="store_true")
    p_ho.set_defaults(func=cmd_handoff)

    p_st = sub.add_parser("status", help="Alias for handoff resume --json")
    p_st.add_argument("--repo", required=True)
    p_st.add_argument("--json", action="store_true", default=True)
    p_st.set_defaults(func=lambda a: cmd_handoff(argparse.Namespace(**{**vars(a), "mode": "resume"})))

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
