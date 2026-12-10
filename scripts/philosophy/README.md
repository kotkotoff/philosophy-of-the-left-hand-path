# Maintaining the Philosophy section

Run `python scripts/build_philosophy.py` from the repository root after editing the content. It generates the four static HTML pages and `llms.txt` using Python's standard library. Commit the generated HTML with the sources. There was no pre-existing build or test runner in this repository.

Static HTML navigation and Sources use clean canonical URLs directly, without Worker substitution or JavaScript. Stylesheets and scripts retain relative file paths. For opening the HTML from disk, links also record relative preview filenames in `data-local-href`; `main.js` uses those filenames only under `file://`. Website navigation and all content work without JavaScript; direct disk navigation uses this optional preview helper. Canonical URLs, structured data, sitemaps, and `llms.txt` keep the published URLs.

The builder copies the full stylesheet to `philosophy/styles.<content-hash>.css` and links all four section pages to that file. Commit and deploy this generated CSS with the HTML. Its filename changes whenever the stylesheet changes, so the deployment's year-long immutable CSS cache cannot retain an earlier revision under the same address. Edit only the root `styles.css`; do not edit the generated copy.

The Tenebrosa tab is labeled **Litterae Tenebrarum**; its URL remains `/philosophy/tenebrosa`. The shared H1 is **Conceptual Framework**. Each page retains its own matching title and Open Graph title. Duplicate titles are omitted inside the tabs; section and question headings remain visible. The series title links to the book catalogue, rather than to Foundations.

- `foundations.md` preserves the supplied author's text. The builder adds anchors and restrained cross-references without rewriting the prose.
- `glossary.json` preserves the original 90 definitions as HTML. IDs are permanent. No entry IDs existed on the former Terms page. Optional `corpus` values are `Philosophical Corpus`, `Tenebrosa Trilogy`, and `Both`; omit a label until there is evidence for it. No corpus labels or individual source references were inferred during migration. Optional `sources` and `related` are arrays of objects with `name` and `url` fields and render below a definition.
- `litterae-tenebrarum.md` is the revised supplied Tenebrosa text, preserved verbatim, including its block quotation. It uses the same article layout, table of contents, anchors, and Article metadata as Foundations.
- `questions.md` is the supplied Questions and Answers text. Categories use second-level headings, individual questions use third-level headings with permanent links, and answers remain present in the initial HTML. FAQPage metadata is derived from the supplied questions and answers.
- All four routes are now indexable and included in both sitemaps and `llms.txt`; no temporary `noindex` directives remain.
- Existing author IDs and Book metadata are reused from the site's book pages. No bibliographical identifiers or publication dates are fabricated.

Validation: `python scripts/validate_philosophy.py` (requires `beautifulsoup4`) and `node scripts/test_worker.mjs`. The latter tests the real Worker with a simulated ASSETS binding; it does not verify Cloudflare's deployed asset service or account settings. `python scripts/check_philosophy_browser.py` requires Playwright and Chromium.

The repository's `robots.txt` allows all crawlers. Its origin placeholder and those in HTML/sitemaps are replaced by the Worker. Dashboard settings such as Cloudflare WAF rules, Bot Fight Mode, managed robots content, AI crawler blocking, and rate limits are outside repository control and remain unverified. No deployment is performed by these scripts.
