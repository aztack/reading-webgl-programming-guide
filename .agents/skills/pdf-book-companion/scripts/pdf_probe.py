#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf>=1.24.0"]
# ///
"""PDF inspection, page-offset calibration, spoiler-safe search, and page rendering."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

try:
    import pymupdf
except ImportError:
    try:
        import fitz as pymupdf  # type: ignore[no-redef]
    except ImportError:
        sys.stderr.write(
            "Error: pymupdf is required. Run with: uv run scripts/pdf_probe.py ...\n"
        )
        sys.exit(2)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detect_page_number_hint(page_text: str) -> int | None:
    lines = [line.strip() for line in page_text.splitlines() if len(line.strip()) > 0]
    if not lines:
        return None
    candidates = lines[:2] + lines[-2:]
    for item in candidates:
        cleaned = re.sub(r"[—\-–·•|/\s]+", " ", item).strip()
        if re.fullmatch(r"\d{1,4}", cleaned):
            value = int(cleaned)
            if 1 <= value <= 3000:
                return value
        match = re.fullmatch(r"(?:page|p\.?|第)\s*(\d{1,4})\s*(?:页)?", cleaned, re.I)
        if match:
            value = int(match.group(1))
            if 1 <= value <= 3000:
                return value
    return None


def estimate_page_offset(doc: Any, max_scan_pages: int = 40) -> dict[str, Any]:
    limit = min(len(doc), max_scan_pages)
    offset_votes: dict[int, int] = {}
    samples: list[dict[str, Any]] = []
    for idx in range(limit):
        pdf_page = idx + 1
        text = doc[idx].get_text("text") or ""
        printed = detect_page_number_hint(text)
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if idx < 15 or printed is not None:
            samples.append(
                {
                    "pdf_page": pdf_page,
                    "detected_printed_page": printed,
                    "head": lines[0][:80] if lines else "",
                    "tail": lines[-1][:80] if len(lines) > 1 else "",
                }
            )
        if printed is not None and pdf_page >= printed:
            diff = pdf_page - printed
            offset_votes[diff] = offset_votes.get(diff, 0) + 1

    best_offset = 0
    confidence = "low"
    if offset_votes:
        best_offset, votes = max(offset_votes.items(), key=lambda kv: (kv[1], -abs(kv[0])))
        if votes >= 4:
            confidence = "high"
        elif votes >= 2:
            confidence = "medium"
    return {
        "estimated_offset": best_offset,
        "confidence": confidence,
        "votes": {str(k): v for k, v in sorted(offset_votes.items())},
        "early_page_samples": samples[:18],
    }


def format_page_label(pdf_page: int, offset: int | None) -> str:
    if offset is None:
        return f"PDF P.{pdf_page}"
    printed = pdf_page - offset
    if printed >= 1:
        return f"书 P.{printed} (PDF P.{pdf_page})"
    return f"前言/目录 (PDF P.{pdf_page})"


def cmd_inspect(args: argparse.Namespace) -> int:
    pdf_path = Path(args.pdf).expanduser().resolve()
    if not pdf_path.is_file():
        sys.stderr.write(f"PDF not found: {pdf_path}\n")
        return 1

    doc = pymupdf.open(pdf_path)
    page_count = len(doc)
    toc_raw = doc.get_toc(simple=True) or []
    toc = [
        {"level": int(level), "title": str(title).strip(), "pdf_page": int(page)}
        for level, title, page in toc_raw
    ]

    sample_indices = sorted(
        set(
            list(range(min(page_count, args.sample_pages)))
            + [page_count // 4, page_count // 2, (page_count * 3) // 4]
        )
    )
    sample_indices = [i for i in sample_indices if 0 <= i < page_count]
    non_empty_text_pages = 0
    total_sampled_chars = 0
    image_heavy_pages = 0
    for idx in sample_indices:
        text = (doc[idx].get_text("text") or "").strip()
        imgs = doc[idx].get_images(full=False)
        total_sampled_chars += len(text)
        if len(text) >= 40:
            non_empty_text_pages += 1
        elif imgs:
            image_heavy_pages += 1

    is_scanned_likely = (
        len(sample_indices) > 0
        and non_empty_text_pages / len(sample_indices) < 0.25
        and image_heavy_pages > 0
    )
    offset_info = estimate_page_offset(doc)
    meta = doc.metadata or {}

    payload = {
        "pdf_path": str(pdf_path),
        "file_size_bytes": pdf_path.stat().st_size,
        "sha256": sha256_file(pdf_path),
        "page_count": page_count,
        "metadata": {
            "title": (meta.get("title") or "").strip() or pdf_path.stem,
            "author": (meta.get("author") or "").strip(),
            "subject": (meta.get("subject") or "").strip(),
            "keywords": (meta.get("keywords") or "").strip(),
        },
        "text_extraction": {
            "sampled_pages": len(sample_indices),
            "non_empty_text_pages": non_empty_text_pages,
            "total_sampled_chars": total_sampled_chars,
            "scanned_pdf_likely": is_scanned_likely,
        },
        "page_offset_calibration": offset_info,
        "toc_count": len(toc),
        "toc": toc,
    }
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"PDF: {payload['pdf_path']}")
        print(f"Title: {payload['metadata']['title']}")
        print(f"Author: {payload['metadata']['author'] or '(unknown)'}")
        print(f"Pages: {page_count} | SHA256: {payload['sha256'][:16]}...")
        print(
            f"Estimated page offset (pdf - printed): {offset_info['estimated_offset']} "
            f"({offset_info['confidence']})"
        )
        print(
            f"Text extractable: {'NO (likely scanned)' if is_scanned_likely else 'YES'} "
            f"({non_empty_text_pages}/{len(sample_indices)} sampled pages have text)"
        )
        print(f"Embedded TOC entries: {len(toc)}")
        for item in toc[:60]:
            indent = "  " * max(0, item["level"] - 1)
            label = format_page_label(item["pdf_page"], offset_info["estimated_offset"])
            print(f"  {indent}- {item['title']} -> {label}")
        if len(toc) > 60:
            print(f"  ... ({len(toc) - 60} more TOC entries; pass --json for full list)")
    return 0


def cmd_pages(args: argparse.Namespace) -> int:
    pdf_path = Path(args.pdf).expanduser().resolve()
    doc = pymupdf.open(pdf_path)
    total = len(doc)
    start = max(1, args.start)
    end = min(total, args.end)
    if start > end:
        sys.stderr.write(f"Invalid range {args.start}..{args.end} for {total}-page PDF\n")
        return 1

    for pdf_page in range(start, end + 1):
        label = format_page_label(pdf_page, args.offset)
        text = (doc[pdf_page - 1].get_text("text") or "").strip()
        if args.max_chars and len(text) > args.max_chars:
            text = text[: args.max_chars] + "\n...[truncated]..."
        print(f"=== {label} ===")
        print(text if text else "[此页无直接可提取文本，可用 render-page 渲染查看]")
        print()
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    pdf_path = Path(args.pdf).expanduser().resolve()
    doc = pymupdf.open(pdf_path)
    max_page = min(len(doc), args.max_pdf_page) if args.max_pdf_page else len(doc)
    flags = re.IGNORECASE if args.ignore_case else 0
    pattern = re.compile(args.query if args.regex else re.escape(args.query), flags)

    hits: list[dict[str, Any]] = []
    for pdf_page in range(1, max_page + 1):
        text = doc[pdf_page - 1].get_text("text") or ""
        for match in pattern.finditer(text):
            left = max(0, match.start() - args.context)
            right = min(len(text), match.end() + args.context)
            snippet = re.sub(r"\s+", " ", text[left:right]).strip()
            hits.append(
                {
                    "pdf_page": pdf_page,
                    "label": format_page_label(pdf_page, args.offset),
                    "snippet": snippet,
                }
            )
            if len(hits) >= args.limit:
                break
        if len(hits) >= args.limit:
            break

    if args.json:
        print(
            json.dumps(
                {
                    "query": args.query,
                    "searched_up_to_pdf_page": max_page,
                    "spoiler_shield_active": bool(args.max_pdf_page),
                    "hit_count": len(hits),
                    "hits": hits,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
    else:
        scope = (
            f"PDF P.1..{max_page} (防剧透门控已开启)"
            if args.max_pdf_page
            else f"全书 PDF P.1..{max_page}"
        )
        print(f"Search '{args.query}' in {scope}: {len(hits)} hit(s)")
        for item in hits:
            print(f"- [{item['label']}] {item['snippet']}")
    return 0


def cmd_render_page(args: argparse.Namespace) -> int:
    pdf_path = Path(args.pdf).expanduser().resolve()
    doc = pymupdf.open(pdf_path)
    if not (1 <= args.page <= len(doc)):
        sys.stderr.write(f"Page {args.page} out of bounds (1..{len(doc)})\n")
        return 1
    out_path = Path(args.out).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pix = doc[args.page - 1].get_pixmap(dpi=args.dpi)
    pix.save(str(out_path))
    print(str(out_path))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="PDF Book Companion probe utility (TOC, offset, pages, spoiler-safe search, page render)."
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_inspect = sub.add_parser("inspect", help="Inspect metadata, TOC, text extractability, and page offset")
    p_inspect.add_argument("pdf", help="Path to PDF file")
    p_inspect.add_argument("--sample-pages", type=int, default=20)
    p_inspect.add_argument("--json", action="store_true")
    p_inspect.set_defaults(func=cmd_inspect)

    p_pages = sub.add_parser("pages", help="Extract text from a 1-based inclusive PDF page range")
    p_pages.add_argument("pdf", help="Path to PDF file")
    p_pages.add_argument("--start", type=int, required=True)
    p_pages.add_argument("--end", type=int, required=True)
    p_pages.add_argument("--offset", type=int, default=None, help="pdf_page - printed_page")
    p_pages.add_argument("--max-chars", type=int, default=8000)
    p_pages.set_defaults(func=cmd_pages)

    p_search = sub.add_parser("search", help="Search PDF text with optional --max-pdf-page spoiler shield")
    p_search.add_argument("pdf", help="Path to PDF file")
    p_search.add_argument("--query", required=True)
    p_search.add_argument("--regex", action="store_true")
    p_search.add_argument("--ignore-case", action="store_true", default=True)
    p_search.add_argument("--max-pdf-page", type=int, default=None, help="Spoiler shield upper bound")
    p_search.add_argument("--offset", type=int, default=None)
    p_search.add_argument("--context", type=int, default=100)
    p_search.add_argument("--limit", type=int, default=25)
    p_search.add_argument("--json", action="store_true")
    p_search.set_defaults(func=cmd_search)

    p_render = sub.add_parser("render-page", help="Render a PDF page to PNG")
    p_render.add_argument("pdf", help="Path to PDF file")
    p_render.add_argument("--page", type=int, required=True)
    p_render.add_argument("--out", required=True)
    p_render.add_argument("--dpi", type=int, default=150)
    p_render.set_defaults(func=cmd_render_page)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
