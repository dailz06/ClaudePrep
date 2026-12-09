"""Build a single self-contained practice page from the engine template + content files.

Usage:
    python build.py OUTPUT.html content1.js [content2.js ...] [--artifact] [--history FILE_OR_DIR ...]

--artifact  drop the <!doctype>/<html>/<head>/<body> wrapper (claude.ai Artifacts add
            their own). Without it you get a normal page you can open from disk.

--history   progress files from earlier guides (the JSON that a guide's "Export progress"
            button saves, or what history_from_db.py writes). A directory means every *.json
            in it. They are embedded as `const HISTORY=[...]`; a question type that lists
            `from: ['<guide key>:<type key>', ...]` then shows those earlier results, and the
            start page adds them to the silly-mistake tally and the weak-spot list.

The content files are concatenated in the order given and inlined into engine.html
at the /*{{CONTENT}}*/ marker. The first file must define `const COURSE = {...}`
(with a `title`), and later files usually push chapters: COURSE.chapters.push({...}).
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def to_artifact(html):
    """Artifact publishing wraps the page in its own doctype/html/head/body skeleton,
    so strip ours and keep everything from <title> onward."""
    html = re.sub(r"(?is)^.*?(<title>)", r"\1", html, count=1)
    html = re.sub(r"(?i)</?body>|</?html[^>]*>|</?head>", "", html)
    return html


def load_history(paths):
    files = []
    for p in paths:
        p = Path(p)
        files += sorted(p.glob("*.json")) if p.is_dir() else [p]
    hist = []
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("format") != "practice-progress" or "types" not in d:
            print(f"warning: {f} is not a progress export, skipped", file=sys.stderr)
            continue
        hist.append(d)
    # JSON inside <script>: escape < so nothing in it can close the tag
    js = json.dumps(hist, ensure_ascii=False).replace("<", chr(92) + "u003c")
    return "const HISTORY = " + js + ";" + chr(10), len(hist)


def main(argv):
    artifact = "--artifact" in argv
    argv = [a for a in argv if a != "--artifact"]
    hist_paths = []
    if "--history" in argv:
        i = argv.index("--history")
        rest = argv[i + 1:]
        j = next((k for k, a in enumerate(rest) if a.endswith(".js") or a.startswith("--")), len(rest))
        hist_paths, argv = rest[:j], argv[:i] + rest[j:]
    if len(argv) < 3:
        print(__doc__)
        return 1
    out = Path(argv[1])
    parts = [Path(p) for p in argv[2:]]
    content = "\n\n".join(f"/* ===== {p.name} ===== */\n" + p.read_text(encoding="utf-8") for p in parts)
    if "</script" in content.lower():
        print("error: content contains '</script', which would end the script block early", file=sys.stderr)
        return 1
    m = re.search(r"title\s*:\s*(['\"`])(.+?)\1", content)
    title = m.group(2) if m else "Practice"
    n_hist = 0
    if hist_paths:
        hist_js, n_hist = load_history(hist_paths)
        content = "/* ===== history from earlier guides ===== */\n" + hist_js + "\n" + content
    tpl = (HERE / "engine.html").read_text(encoding="utf-8")
    html = tpl.replace("{{TITLE}}", title).replace("/*{{CONTENT}}*/", content)
    # Optional COURSE.search: a plain-text description put in <meta name="claude:search">
    # right after <title> (claude.ai artifacts use it for search). Single-line string only.
    s = re.search(r"\bsearch\s*:\s*(['\"`])(.+?)\1", content)
    if s:
        desc = s.group(2).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;")
        html = html.replace("</title>", '</title>\n<meta name="claude:search" content="' + desc + '">', 1)
    if artifact:
        html = to_artifact(html)
    out.write_text(html, encoding="utf-8")
    print(f"built {out} ({len(html)/1024:.1f} KB) from {len(parts)} content file(s)" + (f" + {n_hist} history file(s)" if hist_paths else "") + f", title: {title}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
