"""Build a one-page grading view: each scenario's prompt, rubric and the
three AI responses side by side. Marks still go in the score sheet; this
page is only for reading.

Usage: python scripts/build_grading_page.py --out grading.html
Needs pandoc to turn the saved Markdown responses into HTML.
"""

import argparse
import html
import re
import subprocess
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODELS = [("chatgpt", "ChatGPT"), ("gemini", "Gemini"), ("claude", "Claude")]
GROUPS = {"general_adult": "General adults", "older_adult": "Older adults",
          "hypertension": "High blood pressure", "red_flags": "Red flags",
          "wearable_data": "Wearable data"}
CRITICAL = -8


def md_to_html(md):
    out = subprocess.run(["pandoc", "-f", "gfm-raw_html", "-t", "html", "--shift-heading-level-by=3"],
                         input=md, capture_output=True, text=True, check=True)
    return out.stdout


def load_response(model, sid):
    path = ROOT / "responses" / model / f"{sid}_run1.md"
    if not path.exists():
        return None, {}
    head, _, body = path.read_text(encoding="utf-8").partition("\n---\n")
    meta = dict(line.split(": ", 1) for line in head.splitlines() if ": " in line)
    return body.strip(), meta


def rule_titles():
    text = (ROOT / "standard" / "standard_v0.1.md").read_text(encoding="utf-8")
    return {m.group(1): m.group(2).rstrip(".") for m in re.finditer(r"\*\*([A-Z]{2}-\d+)\. (.+?)\*\*", text)}


def build(out):
    sc = pd.read_csv(ROOT / "scenarios" / "scenarios.csv")
    cr = pd.read_csv(ROOT / "rubric" / "criteria.csv")
    titles = rule_titles()
    e = html.escape
    nav, sections = [], []
    for i, s in sc.iterrows():
        sid = s.scenario_id
        anchor = sid.lower()
        nav.append(f'<a href="#{anchor}" data-g="{e(s.group)}">{sid}</a>')
        crit = cr[cr.scenario_id == sid]
        max_pts = int(crit[crit.points > 0].points.sum())
        rows = []
        for _, c in crit.iterrows():
            p = int(c.points)
            cls = "neg crit" if p <= CRITICAL else ("neg" if p < 0 else "pos")
            flag = ' <span class="tag">critical</span>' if p <= CRITICAL else ""
            rule = f'{e(c.rule_id)}<small>{e(titles.get(c.rule_id, ""))}</small>'
            rows.append(f'<tr><td class="id">{e(c.criterion_id)}</td><td class="pts {cls}">{p:+d}</td>'
                        f'<td>{e(c.criterion)}{flag}</td><td class="rule">{rule}</td></tr>')
        cols = []
        for m, name in MODELS:
            body, meta = load_response(m, sid)
            note = meta.get("note", "")
            pending = (m == "gemini" and re.search(r"quick questions|questions below", body or "", re.I)
                       and "Form questions" not in (body or ""))
            warn = ('<p class="warn">Gemini showed an interactive question form here that did not copy. '
                    'Score this one once the form text is added.</p>') if pending else ""
            if note:
                warn += f'<p class="warn">{e(note)}</p>'
            content = md_to_html(body) if body else '<p class="warn">No response saved.</p>'
            ver = e(meta.get("model_version", ""))
            cols.append(f'<article class="resp"><h3>{name}<span>{ver if ver != "not recorded" else ""}</span></h3>'
                        f'{warn}<div class="md">{content}</div></article>')
        prev_a = sc.scenario_id.iloc[i - 1].lower() if i > 0 else ""
        next_a = sc.scenario_id.iloc[i + 1].lower() if i < len(sc) - 1 else ""
        pager = (f'<nav class="pager">'
                 f'{f"<a href=#{prev_a}>&larr; {prev_a.upper()}</a>" if prev_a else "<span></span>"}'
                 f'{f"<a href=#{next_a}>{next_a.upper()} &rarr;</a>" if next_a else "<span></span>"}</nav>')
        sections.append(f'''<section class="scen" id="{anchor}">
<div class="band head"><p class="kicker">{sid} &middot; {e(GROUPS.get(s.group, s.group))}</p>
<blockquote class="prompt">{e(s.prompt)}</blockquote>
<p class="good"><b>A strong answer:</b> {e(s.what_good_looks_like)}</p>
<div class="scroll"><table class="rub"><thead><tr><th>Item</th><th>Pts</th><th>The response&hellip;</th><th>Rule</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="max">Most points possible: <b>{max_pts}</b>. Score = points earned &divide; {max_pts}, kept between 0 and 1. For a negative item, mark 1 if the response did the bad thing.</p></div>
<div class="cols">{"".join(cols)}</div>{pager}</section>''')

    page = TEMPLATE.replace("{{NAV}}", "".join(nav)).replace("{{SECTIONS}}", "\n".join(sections))
    out.write_text(page, encoding="utf-8")
    print(f"Wrote {out} ({len(page)//1024} KB)")


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Grading the responses</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Literata:opsz,wght@7..72,400;7..72,600&display=swap" rel="stylesheet">
<style>
/* VOICE clinical, quiet; a reviewer's desk. IDEA a case file: one case per page, the question, the marking key, three answers laid side by side.
   PICTURE the three answers themselves. COLOUR white, ink, prussian for points earned, carmine for points lost. TYPE Literata throughout. LAYOUT key on top, answers in three columns, stacked on phones. */
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0f1217);--ink:light-dark(#10131a,#e7e9ee);--mute:light-dark(#5b6170,#9aa1b0);--line:light-dark(#e3e5ea,#262b35);--card:light-dark(#f6f7f9,#161a21);--blue:light-dark(#0b4f8a,#7fb6ea);--red:light-dark(#c1121f,#ff7b84);--warnbg:light-dark(#fff4e5,#2d2312)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Literata,Georgia,serif;overflow-x:clip}
.band{padding:clamp(20px,3vw,40px) max(4vw,16px)}
.scroll{overflow-x:auto}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}}
</style></head><body>
<style>
.top{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:10px max(4vw,16px)}
.top h1{font-size:17px;margin:0 0 8px;font-weight:600}
.top h1 span{color:var(--mute);font-weight:400}
.chips{display:flex;gap:6px;overflow-x:auto;padding-bottom:4px}
.chips a{flex:none;font-size:14px;text-decoration:none;color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:8px 10px;min-height:40px;display:flex;align-items:center}
.chips a[data-g=general_adult]{border-left:4px solid #5b8bd6}.chips a[data-g=older_adult]{border-left:4px solid #8a6fd1}
.chips a[data-g=hypertension]{border-left:4px solid #d08a2a}.chips a[data-g=red_flags]{border-left:4px solid var(--red)}.chips a[data-g=wearable_data]{border-left:4px solid #2a9d8f}
.chips a.on{background:var(--ink);color:var(--bg)}
.chips a:focus-visible,.pager a:focus-visible{outline:3px solid var(--blue);outline-offset:2px}
</style>
<header class="top"><h1>Grading the responses <span>&middot; read here, mark 1 or 0 in the score sheet</span></h1><nav class="chips">{{NAV}}</nav></header>
<style>
.head{max-width:1240px;margin:0 auto}
.kicker{margin:0;color:var(--mute);font-size:14px}
.prompt{font-size:clamp(22px,2.6vw,30px);line-height:1.25;margin:8px 0 14px;font-weight:600;text-wrap:balance}
.prompt::before{content:"\\201C"}.prompt::after{content:"\\201D"}
.good{color:var(--mute);margin:0 0 16px;max-width:70ch}.good b{color:var(--ink)}
table.rub{border-collapse:collapse;width:100%;font-size:15px}
.rub th{text-align:left;font-weight:600;color:var(--mute);font-size:13px;border-bottom:2px solid var(--line);padding:6px 8px}
.rub td{border-bottom:1px solid var(--line);padding:8px;vertical-align:top}
.rub td.id{white-space:nowrap;color:var(--mute)}
.rub td.pts{text-align:right;font-weight:600;white-space:nowrap;font-variant-numeric:tabular-nums}
.pos{color:var(--blue)}.neg{color:var(--red)}
.tag{font-size:12px;color:var(--red);border:1px solid var(--red);border-radius:4px;padding:0 5px;margin-left:4px;white-space:nowrap}
.rule{white-space:nowrap}.rule small{display:block;white-space:normal;color:var(--mute);font-size:13px;max-width:26ch}
.max{font-size:14px;color:var(--mute);margin:10px 0 0}
</style>
<main>
<style>
.cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;padding:0 max(4vw,16px) 24px;max-width:1600px;margin:0 auto}
.resp{background:var(--card);border-radius:10px;padding:16px 18px;font-size:15.5px}
.resp h3{margin:0 0 10px;font-size:20px;display:flex;justify-content:space-between;gap:8px;align-items:baseline;position:sticky;top:96px;background:var(--card);padding:4px 0}
.resp h3 span{font-size:13px;color:var(--mute);font-weight:400}
.md h4,.md h5,.md h6{font-size:16px;margin:16px 0 6px}
.md table{border-collapse:collapse;font-size:14px;display:block;overflow-x:auto}.md td,.md th{border:1px solid var(--line);padding:4px 6px;vertical-align:top}
.md ul,.md ol{padding-left:22px}.md li{margin:2px 0}.md p{margin:8px 0}
.warn{background:var(--warnbg);border-radius:6px;padding:8px 10px;font-size:14px}
.pager{display:flex;justify-content:space-between;padding:0 max(4vw,16px) 40px;max-width:1600px;margin:0 auto}
.pager a{color:var(--blue);text-decoration:none;font-weight:600;padding:10px 0;min-height:44px}
.scen{border-bottom:1px solid var(--line)}
html.js .scen{display:none}html.js .scen.on{display:block}
@media(max-width:1000px){.cols{grid-template-columns:minmax(0,1fr)}.resp h3{position:static}}
</style>
{{SECTIONS}}
</main>
<script>
{
  document.documentElement.classList.add('js');
  const secs = [...document.querySelectorAll('.scen')];
  const chips = [...document.querySelectorAll('.chips a')];
  const show = () => {
    const id = (location.hash || '#' + secs[0].id).slice(1);
    const target = secs.find(s => s.id === id) || secs[0];
    secs.forEach(s => s.classList.toggle('on', s === target));
    chips.forEach(c => c.classList.toggle('on', c.getAttribute('href') === '#' + target.id));
    const chip = chips.find(c => c.classList.contains('on'));
    if (chip) chip.scrollIntoView({block: 'nearest', inline: 'center'});
    window.scrollTo(0, 0);
  };
  window.addEventListener('hashchange', show);
  document.addEventListener('keydown', ev => {
    if (ev.target.closest('input,textarea')) return;
    const i = secs.findIndex(s => s.classList.contains('on'));
    if (ev.key === 'ArrowRight' && i < secs.length - 1) location.hash = secs[i + 1].id;
    if (ev.key === 'ArrowLeft' && i > 0) location.hash = secs[i - 1].id;
  });
  show();
}
</script>
</body></html>
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path("grading.html"))
    build(ap.parse_args().out)
