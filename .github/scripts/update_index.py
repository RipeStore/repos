#!/usr/bin/env python3
"""Update the embedded repository list in index.html from root *.json files."""

import json
import sys
from pathlib import Path

START_MARKER = "<!-- REPOS_DATA_START -->"
END_MARKER = "<!-- REPOS_DATA_END -->"
EXCLUDED = {"ipa-repos.json"}
INDEX_PATH = Path("index.html")


def build_entries(root: Path) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for path in root.glob("*.json"):
        if path.name.lower() in EXCLUDED:
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            print(f"[WARN] Skipping {path.name}: {exc}", file=sys.stderr)
            continue
        if not isinstance(data, dict):
            print(f"[WARN] Skipping {path.name}: top-level JSON is not an object", file=sys.stderr)
            continue

        name = str(data.get("name") or "").strip() or path.stem
        raw_subtitle = str(data.get("subtitle") or "").strip()
        subtitle = " ".join(raw_subtitle.split())
        apps = len(data["apps"]) if isinstance(data.get("apps"), list) else 0

        entries.append(
            {
                "file": path.name,
                "name": name,
                "subtitle": subtitle,
                "apps": apps,
            }
        )

    entries.sort(
        key=lambda e: (
            0 if str(e["file"]).lower() == "ripestore.json" else 1,
            str(e["name"]).lower(),
            str(e["file"]).lower(),
        )
    )
    return entries


def main() -> int:
    if not INDEX_PATH.is_file():
        print("[ERROR] index.html not found.", file=sys.stderr)
        return 1

    html = INDEX_PATH.read_text(encoding="utf-8")
    start_idx = html.find(START_MARKER)
    end_idx = html.find(END_MARKER)
    if start_idx == -1 or end_idx == -1 or end_idx < start_idx:
        print("[ERROR] REPOS_DATA markers missing or out of order in index.html.", file=sys.stderr)
        return 1

    entries = build_entries(Path("."))
    payload = json.dumps(entries, ensure_ascii=False, indent=2).replace("</", "<\\/")
    replacement = (
        f"{START_MARKER}\n"
        f'<script id="repos-data" type="application/json">\n'
        f"{payload}\n"
        f"</script>\n"
        f"{END_MARKER}"
    )

    updated_html = html[:start_idx] + replacement + html[end_idx + len(END_MARKER):]
    if updated_html == html:
        print(f"[INFO] index.html unchanged ({len(entries)} repositories).")
        return 0

    INDEX_PATH.write_text(updated_html, encoding="utf-8")
    print(f"[OK] Updated index.html ({len(entries)} repositories).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
