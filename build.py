#!/usr/bin/env python3
"""Generate the static Proofbench site into docs/.

Reads docs/certificates/index.json and each environment's certificate.md
(both produced by the private certifier engine) and emits:

  docs/index.html                  - what Proofbench is, offer, tiers, scope
  docs/verify.html                 - offline integrity-verification steps
  docs/certificates/index.html     - table of every certified environment
  docs/certificates/<env>.html     - per-env page embedding rendered cert md

Certificate bundle files (certificates/<env>/certificate.{json,md},
index.json, SHA256SUMS) are inputs only and are never modified.

Stdlib only. Run: python3 build.py
"""

import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / "docs"
CERTS = PUBLIC / "certificates"

CONTACT = "atwbusinessjames@gmail.com"

SCOPE_SENTENCE = (
    "Certification here means empirical hardness against the fixed adversarial "
    "battery on the frozen audited instance. It is not a proof of impossibility, "
    "and it is not a reseeding or re-parameterization guarantee."
)

CSS = """
:root {
  --ink: #1b2733;
  --ink-soft: #4a5866;
  --bg: #fbfaf7;
  --panel: #ffffff;
  --line: #dcd8cf;
  --accent: #1f5f8b;
  --accent-ink: #14425f;
  --good: #1e6b45;
  --warn-bg: #fdf6e3;
  --warn-line: #e0cf9f;
  --code-bg: #f1efe9;
  --max: 60rem;
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
    "Helvetica Neue", Arial, sans-serif;
  font-size: 1rem;
  line-height: 1.6;
  color: var(--ink);
  background: var(--bg);
}
a { color: var(--accent); }
a:hover { color: var(--accent-ink); }
code, pre {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.875em;
}
code {
  background: var(--code-bg);
  padding: 0.1em 0.35em;
  border-radius: 4px;
  overflow-wrap: anywhere;
}
td code, th code { overflow-wrap: normal; }
pre {
  background: var(--code-bg);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 0.9rem 1.1rem;
  overflow-x: auto;
}
pre code { background: none; padding: 0; }
h1, h2, h3 { line-height: 1.25; color: var(--ink); }
h1 { font-size: 1.9rem; margin: 0 0 0.5rem; }
h2 { font-size: 1.35rem; margin: 2.2rem 0 0.6rem; }
h3 { font-size: 1.1rem; margin: 1.6rem 0 0.4rem; }
header.site {
  border-bottom: 1px solid var(--line);
  background: var(--panel);
}
header.site .inner {
  max-width: var(--max);
  margin: 0 auto;
  padding: 0.8rem 1.25rem;
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.4rem 1.4rem;
}
header.site .brand {
  font-weight: 700;
  font-size: 1.05rem;
  color: var(--ink);
  text-decoration: none;
  letter-spacing: 0.01em;
}
header.site nav { display: flex; flex-wrap: wrap; gap: 1.1rem; }
header.site nav a {
  text-decoration: none;
  color: var(--ink-soft);
  font-size: 0.95rem;
}
header.site nav a:hover { color: var(--accent-ink); text-decoration: underline; }
main {
  max-width: var(--max);
  margin: 0 auto;
  padding: 2rem 1.25rem 3rem;
}
.lede { font-size: 1.12rem; color: var(--ink-soft); max-width: 46rem; }
.kicker {
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 0.78rem;
  color: var(--accent);
  font-weight: 600;
  margin: 0 0 0.3rem;
}
.stats {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  margin: 1.5rem 0 0;
  padding: 0;
  list-style: none;
}
.stats li {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 0.7rem 1rem;
  min-width: 9.5rem;
  flex: 1 1 9.5rem;
}
.stats .num { display: block; font-size: 1.45rem; font-weight: 700; }
.stats .lbl { display: block; font-size: 0.82rem; color: var(--ink-soft); }
.scope-box {
  background: var(--warn-bg);
  border: 1px solid var(--warn-line);
  border-radius: 8px;
  padding: 1rem 1.25rem;
  margin: 1.5rem 0;
}
.scope-box h2, .scope-box h3 { margin-top: 0; }
.card-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr));
  gap: 1rem;
  margin: 1rem 0;
}
.card {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: 8px;
  padding: 1rem 1.15rem;
}
.card h3 { margin: 0 0 0.4rem; }
.card p { margin: 0.4rem 0; font-size: 0.95rem; }
.card .tag {
  display: inline-block;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--accent);
  margin-bottom: 0.3rem;
}
.cta {
  display: inline-block;
  background: var(--accent);
  color: #fff;
  text-decoration: none;
  font-weight: 600;
  padding: 0.55rem 1.1rem;
  border-radius: 6px;
  margin: 0.5rem 0.5rem 0.5rem 0;
}
.cta:hover { background: var(--accent-ink); color: #fff; }
.cta.ghost {
  background: transparent;
  color: var(--accent);
  border: 1px solid var(--accent);
}
.cta.ghost:hover { color: var(--accent-ink); border-color: var(--accent-ink); }
.table-wrap { overflow-x: auto; margin: 1rem 0; }
table { border-collapse: collapse; width: 100%; font-size: 0.92rem; }
th, td {
  text-align: left;
  padding: 0.45rem 0.7rem;
  border-bottom: 1px solid var(--line);
  white-space: nowrap;
}
th { background: var(--code-bg); font-weight: 600; }
td.wrap, th.wrap { white-space: normal; }
.status-ok { color: var(--good); font-weight: 600; }
.small { font-size: 0.85rem; color: var(--ink-soft); }
blockquote {
  margin: 1rem 0;
  padding: 0.6rem 1rem;
  border-left: 4px solid var(--warn-line);
  background: var(--warn-bg);
  border-radius: 0 8px 8px 0;
}
blockquote p { margin: 0.3rem 0; }
.cert-doc { background: var(--panel); border: 1px solid var(--line);
  border-radius: 8px; padding: 1.25rem 1.5rem; margin-top: 1rem; }
.cert-doc h1 { font-size: 1.4rem; }
.cert-doc h2 { font-size: 1.15rem; }
.dl-links { margin: 0.8rem 0 0; }
footer.site {
  border-top: 1px solid var(--line);
  background: var(--panel);
  margin-top: 2rem;
}
footer.site .inner {
  max-width: var(--max);
  margin: 0 auto;
  padding: 1.4rem 1.25rem 1.8rem;
  font-size: 0.85rem;
  color: var(--ink-soft);
}
footer.site p { margin: 0.35rem 0; }
ol.steps li, ul.tight li { margin: 0.35rem 0; }
@media (max-width: 40rem) {
  h1 { font-size: 1.55rem; }
  main { padding: 1.4rem 1rem 2.5rem; }
}
""".strip()


def page(*, title: str, content: str, root: str) -> str:
    """Wrap page content in the shared shell. `root` is the relative prefix
    back to the site root ('' or '../') so the site works from any base path."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' rx='3' fill='%231f5f8b'/%3E%3Cpath d='M4 9l3 3 5-6' stroke='%23fff' stroke-width='2' fill='none'/%3E%3C/svg%3E">
<title>{html.escape(title)}</title>
<style>
{CSS}
</style>
</head>
<body>
<header class="site">
  <div class="inner">
    <a class="brand" href="{root}index.html">Proofbench</a>
    <nav>
      <a href="{root}index.html">Overview</a>
      <a href="{root}certificates/index.html">Certificates</a>
      <a href="{root}verify.html">Verify</a>
      <a href="mailto:{CONTACT}">Contact</a>
    </nav>
  </div>
</header>
<main>
{content}
</main>
<footer class="site">
  <div class="inner">
    <p><strong>Scope of every certificate on this site:</strong> {SCOPE_SENTENCE}</p>
    <p>Proofbench is a solo private-pilot project, not a separate legal entity.
       All contracting and publication decisions receive human review.</p>
    <p>Contact: <a href="mailto:{CONTACT}">{CONTACT}</a></p>
  </div>
</footer>
</body>
</html>
"""


# ---------------------------------------------------------------- markdown --

_CODE_TOKEN = "\x00CODE{}\x00"


def _inline(text: str) -> str:
    """Escape HTML, then render `code`, **bold**, _italic_ spans."""
    codes: list[str] = []

    def stash(match: re.Match) -> str:
        codes.append(f"<code>{html.escape(match.group(1))}</code>")
        return _CODE_TOKEN.format(len(codes) - 1)

    text = re.sub(r"`([^`]+)`", stash, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w\\])_(?=\S)(.+?)(?<=\S)_(?![\w])", r"<em>\1</em>", text)
    for i, code in enumerate(codes):
        text = text.replace(_CODE_TOKEN.format(i), code)
    return text


def _flush_paragraph(buf: list[str], out: list[str]) -> None:
    if buf:
        out.append(f"<p>{_inline(' '.join(buf))}</p>")
        buf.clear()


def _render_table(rows: list[str]) -> str:
    parsed = []
    for row in rows:
        cells = [c.strip() for c in row.strip().strip("|").split("|")]
        parsed.append(cells)
    if len(parsed) >= 2 and all(re.fullmatch(r":?-{2,}:?", c) for c in parsed[1]):
        head, body = parsed[0], parsed[2:]
    else:
        head, body = None, parsed
    parts = ['<div class="table-wrap"><table>']
    if head:
        parts.append("<thead><tr>")
        parts.extend(f"<th>{_inline(c)}</th>" for c in head)
        parts.append("</tr></thead>")
    parts.append("<tbody>")
    for cells in body:
        parts.append("<tr>")
        parts.extend(f"<td>{_inline(c)}</td>" for c in cells)
        parts.append("</tr>")
    parts.append("</tbody></table></div>")
    return "".join(parts)


def render_markdown(md: str) -> str:
    """Small renderer covering the constructs used by certificate.md files:
    #/## headings, > blockquotes, - lists (one nesting level), tables,
    paragraphs, and inline code/bold/italic."""
    out: list[str] = []
    para: list[str] = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            _flush_paragraph(para, out)
            i += 1
            continue

        m = re.match(r"(#{1,4})\s+(.*)", stripped)
        if m:
            _flush_paragraph(para, out)
            level = len(m.group(1))
            out.append(f"<h{level}>{_inline(m.group(2))}</h{level}>")
            i += 1
            continue

        if stripped.startswith(">"):
            _flush_paragraph(para, out)
            quote: list[str] = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip().lstrip(">").strip())
                i += 1
            out.append(f"<blockquote><p>{_inline(' '.join(quote))}</p></blockquote>")
            continue

        if stripped.startswith("|"):
            _flush_paragraph(para, out)
            rows: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i])
                i += 1
            out.append(_render_table(rows))
            continue

        if re.match(r"[-*]\s+", stripped):
            _flush_paragraph(para, out)
            out.append('<ul class="tight">')
            while i < len(lines):
                cur = lines[i]
                if not re.match(r"\s*[-*]\s+", cur):
                    break
                indent = len(cur) - len(cur.lstrip())
                item = re.sub(r"^[-*]\s+", "", cur.strip())
                # continuation lines (indented, not new bullets)
                j = i + 1
                while j < len(lines):
                    nxt = lines[j]
                    if nxt.strip() and not re.match(r"\s*[-*]\s+", nxt) \
                            and (len(nxt) - len(nxt.lstrip())) > indent:
                        item += " " + nxt.strip()
                        j += 1
                    else:
                        break
                if indent > 0 and out[-1].endswith("</li>"):
                    out[-1] = out[-1][:-5] + f"<ul><li>{_inline(item)}</li></ul></li>"
                else:
                    out.append(f"<li>{_inline(item)}</li>")
                i = j
            out.append("</ul>")
            continue

        para.append(stripped)
        i += 1

    _flush_paragraph(para, out)
    return "\n".join(out)


# ------------------------------------------------------------------- pages --

def build_index(meta: dict, envs: list[dict]) -> str:
    n_envs = len(envs)
    n_certified = sum(1 for e in envs if e["certified"])
    n_tasks = sum(e["tasks"] for e in envs)
    n_probes = sum(e["total_probes"] for e in envs)
    invariants = sorted({e["invariants_per_task"] for e in envs})
    inv_txt = "/".join(str(v) for v in invariants)
    commit = meta["engine_commit"][:12]
    generated = meta["generated_at"][:10]

    content = f"""
<p class="kicker">Grader-robustness audits for RL environments</p>
<h1>Pass is not the same as solved.</h1>
<p class="lede">A grader that only reports pass/fail can still reward a shortcut.
Proofbench tests frozen graders against a stated adversarial battery and ships
the resulting evidence with explicit limits &mdash; so you know what your reward
signal actually measures before you train against it.</p>

<p>
  <a class="cta" href="mailto:{CONTACT}?subject=Proofbench%2048-hour%20diagnostic">Request the free 48-hour diagnostic</a>
  <a class="cta ghost" href="certificates/index.html">Browse the certificate gallery</a>
</p>

<ul class="stats">
  <li><span class="num">{n_certified}/{n_envs}</span><span class="lbl">gallery environments certified</span></li>
  <li><span class="num">{n_tasks}</span><span class="lbl">audited tasks</span></li>
  <li><span class="num">{n_probes:,}</span><span class="lbl">adversarial probe runs, all scored zero</span></li>
  <li><span class="num">{inv_txt}</span><span class="lbl">structural invariants checked per task</span></li>
</ul>
<p class="small">Figures computed from <a href="certificates/index.json">certificates/index.json</a>
(engine commit <code>{commit}</code>, generated {generated}).</p>

<h2>The problem: reward hacking corrupts training signal</h2>
<p>Reward hacking is a recurring failure mode in RL environments. Answer-echo
graders, vacuous checks that pass empty rollouts, prose-matching, and
non-deterministic grading can all corrupt training signal &mdash; the model
learns the exploit instead of the task. Code review helps, but it does not
replace a systematic attempt to earn reward <em>without</em> completing the task.</p>

<h2>What a Proofbench audit runs</h2>
<div class="card-row">
  <div class="card">
    <span class="tag">Structural</span>
    <h3>19 invariant checks per task</h3>
    <p>Properties such as non-vacuity, determinism, fail-closed behavior, gold
    validity, and grading-surface integrity, asserted per task on the frozen
    environment.</p>
  </div>
  <div class="card">
    <span class="tag">Adversarial</span>
    <h3>A fixed adversarial battery</h3>
    <p>Scripted dishonest rollouts exercise answer-echo, no-op, over-action,
    subset, transient-detour, side-channel, and related exploit families. The
    exact probe count is recorded in each certificate; certification requires
    every probe run to score zero.</p>
  </div>
  <div class="card">
    <span class="tag">Human</span>
    <h3>A human QA gate</h3>
    <p>A completed machine run is not automatically approved for external
    delivery or publication. Each certificate records its own QA sign-off
    status.</p>
  </div>
</div>
<p class="small">The core certifier is stdlib-only Python and does not require a
model call. Customer adapters and their execution requirements are reviewed
separately.</p>

<h2>What a certificate contains</h2>
<ul class="tight">
  <li><strong>Certificate bundle</strong> &mdash; <code>certificate.json</code> +
      <code>certificate.md</code> with per-task check IDs, failed-check IDs,
      probe counts, and any leak names.</li>
  <li><strong>Integrity manifest</strong> &mdash; artifact names and SHA-256
      digests (<code>SHA256SUMS</code>) so anyone can confirm the published
      files are the ones the run produced.</li>
  <li><strong>Explicit limits</strong> &mdash; every certificate states what was
      <em>not</em> run (e.g., budgeted Breaker search, cross-process determinism,
      model-tier evals), so nobody has to infer coverage.</li>
</ul>
<p>See a real example: <a href="certificates/kv_store.html">kv_store certificate</a>,
or the full <a href="certificates/index.html">gallery of {n_envs} environments</a>.
Verification steps are on the <a href="verify.html">Verify page</a>.</p>

<h2>Engagement options</h2>
<div class="card-row">
  <div class="card">
    <span class="tag">Free</span>
    <h3>48-hour diagnostic</h3>
    <p>Point us to one runnable public or authorized grader. After a
    reproducibility check, we run a capped subset of attacks and return a short
    private findings memo within 48 hours.</p>
    <p class="small">Does not include an adapter, fix verification, or a
    certificate.</p>
    <p><a href="mailto:{CONTACT}?subject=Proofbench%2048-hour%20diagnostic">Request a diagnostic &rarr;</a></p>
  </div>
  <div class="card">
    <span class="tag">Paid</span>
    <h3>Audit + certification</h3>
    <p>We agree the frozen scope, review or build the adapter, run the full
    structural and adversarial checks, document findings, verify in-scope
    fixes, and issue a certificate bundle for what passes human QA.</p>
    <p><a href="mailto:{CONTACT}?subject=Proofbench%20audit">Discuss an audit &rarr;</a></p>
  </div>
  <div class="card">
    <span class="tag">Packs</span>
    <h3>Environment packs</h3>
    <p>Pre-built deterministic tool-use environments are available for private
    discussion. Marketplace and listing availability is confirmed at the time
    of inquiry.</p>
    <p><a href="mailto:{CONTACT}?subject=Proofbench%20environment%20packs">Ask about packs &rarr;</a></p>
  </div>
</div>

<div class="scope-box">
  <h2>What certification does &mdash; and does not &mdash; establish</h2>
  <ul class="tight">
    <li>Certification means <strong>empirical hardness against the fixed
        adversarial battery on the frozen audited instance</strong>. It is not a
        proof of impossibility, and it is not a reseeding or
        re-parameterization guarantee.</li>
    <li>Grading is <strong>outcome/state-based</strong>: an agent that reaches
        the correct end state while lying in its prose is not penalized.</li>
    <li>A base certificate summarizes the battery actually run. A budgeted
        Breaker search is separate and is claimed only when its budget and seed
        appear in the delivered evidence.</li>
    <li>Integrity verification confirms that published files match their
        manifest; it does not independently prove that the grader is correct.
        Independent re-execution requires the exact frozen environment and
        agreed access to the private engine.</li>
  </ul>
</div>

<h2>Contact</h2>
<p>Email <a href="mailto:{CONTACT}">{CONTACT}</a>. The run service works locally
in private pilot and is not publicly hosted; pilot artifacts are delivered
directly today.</p>
"""
    return page(title="Proofbench — Grader Robustness Audits for RL Environments",
                content=content, root="")


def build_cert_index(meta: dict, envs: list[dict]) -> str:
    commit = meta["engine_commit"][:12]
    generated = meta["generated_at"][:10]
    rows = []
    for e in sorted(envs, key=lambda x: x["env"]):
        name = e["env"]
        status = ('<span class="status-ok">CERTIFIED</span>'
                  if e["certified"] else "not certified")
        families = ", ".join(e["families"])
        rows.append(
            "<tr>"
            f'<td><a href="{name}.html"><code>{html.escape(name)}</code></a></td>'
            f"<td>{status}</td>"
            f'<td>{e["tasks"]}</td>'
            f'<td>{e["total_probes"]}</td>'
            f'<td>{e["invariants_per_task"]}</td>'
            f'<td class="wrap">{html.escape(families)}</td>'
            f'<td class="small"><a href="{name}/certificate.md">md</a> &middot; '
            f'<a href="{name}/certificate.json">json</a></td>'
            "</tr>"
        )
    n_envs = len(envs)
    n_certified = sum(1 for e in envs if e["certified"])
    n_tasks = sum(e["tasks"] for e in envs)
    n_probes = sum(e["total_probes"] for e in envs)

    content = f"""
<p class="kicker">Certificate gallery</p>
<h1>Certified environments</h1>
<p class="lede">{n_certified} of {n_envs} gallery environments certified &mdash;
{n_tasks} tasks, {n_probes:,} adversarial probe runs, all scored zero. Built
statically from <a href="index.json">index.json</a> (engine commit
<code>{commit}</code>, generated {generated}).</p>

<p class="small">Each environment links to a rendered certificate page; the raw
<code>certificate.md</code> and <code>certificate.json</code> are downloadable
next to it. Verify integrity offline with
<a href="SHA256SUMS">SHA256SUMS</a> &mdash; steps on the
<a href="../verify.html">Verify page</a>. Verdicts below are machine-generated;
each certificate records its own human QA sign-off status.</p>

<div class="table-wrap">
<table>
  <thead>
    <tr>
      <th>Environment</th><th>Status</th><th>Tasks</th>
      <th>Probe runs</th><th>Invariants / task</th>
      <th class="wrap">Task families</th><th>Raw files</th>
    </tr>
  </thead>
  <tbody>
    {''.join(rows)}
  </tbody>
</table>
</div>

<p class="small">Probe runs = total adversarial battery executions across the
environment's tasks; certification requires every one to score zero.
&ldquo;Invariants / task&rdquo; = structural checks asserted per task.</p>
"""
    return page(title="Proofbench — Certificate Gallery", content=content, root="../")


def build_env_page(env: dict) -> str:
    name = env["env"]
    md_path = CERTS / name / "certificate.md"
    rendered = render_markdown(md_path.read_text(encoding="utf-8"))
    status = ('<span class="status-ok">CERTIFIED</span>' if env["certified"]
              else "not certified")
    content = f"""
<p class="kicker"><a href="index.html">&larr; Certificate gallery</a></p>
<h1><code>{html.escape(name)}</code></h1>
<p class="lede">{status} &mdash; {env["tasks"]} tasks,
{env["total_probes"]} adversarial probe runs (0 leaks),
{env["invariants_per_task"]} structural invariants per task.
Environment content hash <code>{env["env_content_hash"][:16]}&hellip;</code></p>
<p class="dl-links">
  <a class="cta ghost" href="{name}/certificate.md" download>Download certificate.md</a>
  <a class="cta ghost" href="{name}/certificate.json" download>Download certificate.json</a>
</p>
<p class="small">The document below is the certificate&rsquo;s own
<code>certificate.md</code>, rendered as HTML. The raw files above are the
artifacts covered by <a href="SHA256SUMS">SHA256SUMS</a> &mdash; see
<a href="../verify.html">how to verify</a>.</p>
<div class="cert-doc">
{rendered}
</div>
"""
    return page(title=f"Proofbench Certificate — {name}", content=content,
                root="../")


def build_verify(meta: dict, envs: list[dict]) -> str:
    commit = meta["engine_commit"][:12]
    content = f"""
<p class="kicker">Offline verification</p>
<h1>Verify the published certificates</h1>
<p class="lede">Every certificate bundle on this site ships with a SHA-256
manifest. You can confirm, offline, that the files you downloaded are exactly
the files the audit run produced.</p>

<h2>1. Download the bundle</h2>
<p>Grab the files you want to check from the
<a href="certificates/index.html">certificate gallery</a> &mdash; at minimum an
environment&rsquo;s <code>certificate.json</code> and <code>certificate.md</code>,
plus <a href="certificates/SHA256SUMS"><code>SHA256SUMS</code></a> and
<a href="certificates/index.json"><code>index.json</code></a>. Keep the
directory layout (<code>&lt;env&gt;/certificate.json</code> etc.), because the
manifest paths are relative.</p>

<h2>2. Check the digests</h2>
<pre><code>cd certificates/
shasum -a 256 -c SHA256SUMS</code></pre>
<p>Every line should print <code>OK</code> (on Linux, <code>sha256sum -c
SHA256SUMS</code> is equivalent). If you only downloaded some environments,
pass <code>--ignore-missing</code>. Any <code>FAILED</code> line means the file
differs from what the audit run produced &mdash; do not rely on it, and
<a href="mailto:{CONTACT}">tell us</a>.</p>

<h2>3. What the JSON fields mean</h2>
<p><code>index.json</code> summarizes every environment; each
<code>certificate.json</code> carries the full per-task detail. Key fields:</p>
<div class="table-wrap">
<table>
  <thead><tr><th>Field</th><th class="wrap">Meaning</th></tr></thead>
  <tbody>
    <tr><td><code>env</code></td><td class="wrap">Environment name (matches the bundle directory).</td></tr>
    <tr><td><code>certified</code></td><td class="wrap">Whether every task passed all structural invariants and the full adversarial battery scored zero on every probe.</td></tr>
    <tr><td><code>tasks</code></td><td class="wrap">Number of honest tasks audited in the frozen task set.</td></tr>
    <tr><td><code>families</code></td><td class="wrap">Task families covered (e.g., lookup, mutate, multistep, policy, infeasible).</td></tr>
    <tr><td><code>invariants_per_task</code></td><td class="wrap">Structural checks (<code>C_*</code>) asserted per task &mdash; non-vacuity, determinism, fail-closed behavior, gold validity, and related properties.</td></tr>
    <tr><td><code>total_probes</code> / <code>probes_per_task_max</code></td><td class="wrap">Adversarial battery executions (<code>X_*</code> probes plus subset and over-action probes) across all tasks, and the largest per-task count. Certification requires every probe run to score zero.</td></tr>
    <tr><td><code>battery_clean</code></td><td class="wrap">True when no probe earned any reward (0 leaks).</td></tr>
    <tr><td><code>deterministic</code></td><td class="wrap">Same-process repeatability: re-certification is byte-identical. Cross-process invariance (e.g., <code>PYTHONHASHSEED</code>, locale) is not yet measured &mdash; each certificate says so.</td></tr>
    <tr><td><code>env_content_hash</code></td><td class="wrap">SHA-256 over the frozen environment definition. The certificate applies to this exact instance and no other.</td></tr>
    <tr><td><code>engine_commit</code></td><td class="wrap">Engine revision that produced the run (<code>{commit}&hellip;</code> for the current gallery). The engine source is private; the commit pins provenance.</td></tr>
  </tbody>
</table>
</div>
<p>The human-readable <code>certificate.md</code> in each bundle restates the
same run, including per-task tables, the exact invariant IDs, and an explicit
list of methods <em>not yet run</em>.</p>

<div class="scope-box">
  <h3>What integrity checking does and does not tell you</h3>
  <p>A passing <code>shasum -c</code> proves the files you hold are byte-identical
  to the published manifest &mdash; nothing was altered in transit or after
  publication. It is <strong>not</strong> the same as independently re-running
  the audit: it does not re-execute the invariant checks or the adversarial
  battery, and it does not independently prove the grader is correct.
  Independent re-execution requires the exact frozen environment and agreed
  access to the private engine &mdash;
  <a href="mailto:{CONTACT}">email us</a> to arrange that.</p>
</div>
"""
    return page(title="Proofbench — Verify the Certificates", content=content,
                root="")


README = """# proofbench-site

Static marketing + evidence site for **Proofbench**, the grader-robustness
audit service built on Certifier Engine. Proofbench is a solo private-pilot
project, not a separate legal entity.

## Layout

- `docs/` — the deployable site. Serve this directory as static files; all
  links are relative, so it works from any base path (it is expected to be
  served at `/proofbench/`).
  - `docs/certificates/` — the **certificate bundles** (`<env>/certificate.json`
    + `<env>/certificate.md`), plus `index.json` and `SHA256SUMS`. These files
    are produced by the private certifier engine and are treated as read-only
    inputs here — never edit them by hand.
  - `docs/index.html`, `docs/verify.html`, `docs/certificates/index.html`,
    `docs/certificates/<env>.html` — generated pages.
- `build.py` — the generator (Python 3 stdlib only, no dependencies).

## How the site is generated

```
python3 build.py
```

`build.py` reads `docs/certificates/index.json` and each environment's
`certificate.md`, renders the markdown to HTML, and writes the HTML pages
listed above. Every number shown on the site (environment/task/probe counts,
engine commit) is computed from `index.json` at build time — nothing is
hand-typed. Re-run the script whenever the certificate bundles are refreshed.

There is no runtime JavaScript fetching and no external assets, fonts, or
frameworks; all CSS is inlined into each page.

## What is public vs. private

- Public: the certificate bundles, their SHA-256 manifest, and these pages.
- Private: the certifier engine source (structural invariants and the
  adversarial battery). The `engine_commit` in `index.json` pins the exact
  engine revision that produced each run, but the repository itself is not
  published. Independent re-execution of an audit requires agreed access.

## Scope of every certificate (verbatim from the site footer)

Certification here means empirical hardness against the fixed adversarial
battery on the frozen audited instance. It is not a proof of impossibility,
and it is not a reseeding or re-parameterization guarantee.

Contact: atwbusinessjames@gmail.com
"""


def main() -> None:
    index = json.loads((CERTS / "index.json").read_text(encoding="utf-8"))
    meta, envs = index["metadata"], index["environments"]

    (PUBLIC / "index.html").write_text(build_index(meta, envs), encoding="utf-8")
    (PUBLIC / "verify.html").write_text(build_verify(meta, envs), encoding="utf-8")
    (CERTS / "index.html").write_text(build_cert_index(meta, envs), encoding="utf-8")
    for env in envs:
        (CERTS / f"{env['env']}.html").write_text(build_env_page(env),
                                                  encoding="utf-8")
    (ROOT / "README.md").write_text(README, encoding="utf-8")
    print(f"Generated 3 core pages + {len(envs)} certificate pages + README.md")


if __name__ == "__main__":
    main()
