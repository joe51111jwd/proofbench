# proofbench-site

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
