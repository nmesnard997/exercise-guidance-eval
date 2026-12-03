"""Split collected response documents into one file per response.

Responses were collected into one document per AI (Word or text), with a
label line before each response:

    === GA01 | ChatGPT ===
    PROMPT: <the prompt, exactly as sent>
    <the response, pasted from the app's copy button>

This script finds each label, checks the prompt against scenarios.csv,
and writes responses/<model>/<scenario_id>_run1.md with the header that
PROTOCOL.md asks for. Word files are converted with pandoc so lists,
bold text and tables survive.

Usage:
  python scripts/split_responses.py --docs ChatGPT.docx Gemini.docx Claude.docx \
      --versions chatgpt="GPT-5.x" gemini="..." claude="..." \
      --dates chatgpt=2026-12-02 gemini=2026-12-02 claude=2026-12-02
"""

import argparse
import csv
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABEL = re.compile(r"^=== ([A-Z]{2}\d{2}) \\?\| (ChatGPT|Gemini|Claude) ===\s*$")
SECTION_BREAK = re.compile(r"^(\**AI: |#{5,})")
TEMPLATE_TAIL = re.compile(r"\n*(Model version \(as shown in the app\):.*|Date(\(s\))? collected:.*)$", re.S)


def to_text(path):
    if path.suffix.lower() == ".docx":
        result = subprocess.run(["pandoc", str(path), "-t", "gfm", "--wrap=none"],
                                capture_output=True, text=True, check=True)
        return result.stdout
    return path.read_text(encoding="utf-8")


def split(text):
    """Return a list of {sid, model, prompt, body} in document order."""
    out, cur = [], None
    for line in text.splitlines():
        m = LABEL.match(line.strip())
        if m:
            cur = {"sid": m.group(1), "model": m.group(2), "lines": []}
            out.append(cur)
            continue
        if SECTION_BREAK.match(line.strip()):
            cur = None
            continue
        if cur is not None:
            cur["lines"].append(line)
    for s in out:
        body = "\n".join(s.pop("lines")).strip()
        m = re.match(r"PROMPT:\s*(.*?)\n", body + "\n")
        s["prompt"] = m.group(1).strip() if m else ""
        body = body[m.end():].strip() if m else body
        body = TEMPLATE_TAIL.sub("", body).strip()
        # Drop empty headings left behind by pasting, then extra blank lines.
        body = re.sub(r"^#+[ \t]*$", "", body, flags=re.M)
        body = re.sub(r"\n{3,}", "\n\n", body).strip()
        s["body"] = body
    return out


def normalize(t):
    t = t.replace("\\", "").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", t).strip()


def parse_pairs(pairs):
    return dict(p.split("=", 1) for p in pairs or [])


def main(docs, versions, dates, notes, out_dir):
    prompts = {r["scenario_id"]: r["prompt"]
               for r in csv.DictReader(open(ROOT / "scenarios" / "scenarios.csv", encoding="utf-8"))}
    seen = {}
    for doc in docs:
        for s in split(to_text(doc)):
            key = (s["model"].lower(), s["sid"])
            if key in seen:
                if normalize(seen[key]["body"]) != normalize(s["body"]):
                    raise ValueError(f"{key} appears twice with different text ({doc})")
                continue  # an identical copy pasted into another document
            if normalize(s["prompt"]) != normalize(prompts[s["sid"]]):
                raise ValueError(f"{key}: prompt does not match scenarios.csv")
            if not s["body"] or "paste response here" in s["body"]:
                raise ValueError(f"{key}: response is empty")
            seen[key] = s

    for (model, sid), s in sorted(seen.items()):
        path = out_dir / model / f"{sid}_run1.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        header = [f"model: {model}",
                  f"model_version: {versions.get(model, 'not recorded')}",
                  f"date: {dates.get(model, 'not recorded')}",
                  "run: 1",
                  f"scenario_id: {sid}"]
        if (model, sid) in notes:
            header.append(f"note: {notes[(model, sid)]}")
        path.write_text("\n".join(header) + "\n---\n\n" + s["body"] + "\n", encoding="utf-8")
    counts = {}
    for model, _ in seen:
        counts[model] = counts.get(model, 0) + 1
    print(f"Wrote {len(seen)} responses: {counts}")
    return seen


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--docs", nargs="+", type=Path, required=True)
    ap.add_argument("--versions", nargs="*", help='model="version as shown in the app"')
    ap.add_argument("--dates", nargs="*", help="model=YYYY-MM-DD")
    ap.add_argument("--out", type=Path, default=ROOT / "responses")
    args = ap.parse_args()
    main(args.docs, parse_pairs(args.versions), parse_pairs(args.dates), {}, args.out)
