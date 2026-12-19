# Maintaining Living Conjectures

## Manual upload and local use

The repository root contains README.md, .github, data, docs, tests and tools. Keep them together. Open docs/index.html locally for a searchable catalog or docs/edition.html for the self-contained book. Search runs in the browser, with no external scripts or network requests. Without JavaScript the entire index remains readable.

For publication, copy the contents into a local checkout of your target repository. Review the diff and push through your own Git client. Do not upload the ZIP as the only repository file. For a manual browser upload, add the root files, .github, tools, tests, releases and data first. Then upload the files directly inside docs (excluding read) to docs. Finally upload docs/read to docs/read. Confirm that hidden GitHub configuration files are present. Intermediate uploads can fail CI until all batches are present. Enable Issues and Actions. The optional [GitHub Pages configuration](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) serves the main branch and /docs. After publishing, add your own repository and site links to the README. No hosted site, DOI or GitHub organization is assumed.

## Data contract

- data/entries/LC-NNNN.json is the source of truth for one proposal. Reserve a new unused permanent ID across all fields. Use a lower-case field and topic slug, a readable collection name and English editorial fields. Keep title, claim, stakes, credit, gap, test, defeat and invite separate.
- data/sources.json is keyed by PMID. Preserve the indexed author order, year, title and DOI. Verify attribution, publication status and relevance. Cite every entry in the sources array by its one-based position in the credit paragraph.
- Each search record stores a UTC date, Europe PMC query, hit count and a sample of returned PMIDs. Add at least two distinct queries. Record new searches separately when evidence changes. Never interpret a zero-hit search as proof of originality.
- A correction increments revision and appends a dated English history entry. Decisions beyond open editorial status require a public HTTPS decision link. A materially different prediction needs a new identifier. Retire old pages in place. See GOVERNANCE.md.
- Schema 2 requires collection and searches. English is the canonical text. The v1 Chinese paths point to the English successor, and earlier text remains in the founding archive. Clients should inspect schema before loading data, ignore unknown optional fields and reject unsupported major formats. Keep a migration note and earlier export for future breaking changes.

## Build and check

Use Python 3.11 or newer with its standard library. From the repository root run:

~~~sh
python3 tools/build.py
python3 tools/edition.py
python3 tools/build.py --check
python3 tools/edition.py --check
python3 -m unittest discover -s tests -v
~~~

Commit both the inputs and generated outputs, including CATALOG.md. Change style.css, signal.svg and filter.js in docs directly. The signal artwork is decorative. To export a PDF, open docs/edition.html in Chromium, select A4, no margins, 100% scale, background graphics on and browser headers off. Inspect the page breaks and citations. If an entry is long, revise the layout before tagging.

## Release checklist

1. Review search logs, author credit, competing explanations, privacy, licensing and conflicts. Record status separately from peer review. Keep raw clinical data and model logs outside the repository.
2. Check the local build and CI. The workflow only reads repository content. Enable protected branches and independent review for changes where available.
3. Update CHANGELOG.md, README.md, CITATION.cff, SELECTION.md, the version fields in tools/build.py and the print-cover date in tools/edition.py. Review all counts and links. Check old entry URLs and small-screen layout.
4. Tag a tested commit and retain the ZIP, checksum and previous export. Correct errors by a reviewed revert or follow-up release without erasing negative outcomes.
5. Review incoming corrections, dependency updates and retractions monthly. Revisit prior-work queries quarterly. This cadence is a recommendation, not a running literature bot. Assign at least two maintainers when possible. Transfer roles via GitHub and never share credentials.

## Continuous integration

The GitHub Actions template is stored in `tools/check.yml.example` and is inactive. To enable it with workflow write access, copy it to `.github/workflows/check.yml`. Run the same checks locally from the repository root with Python 3.11 or later.

```sh
python3 tools/build.py --check
python3 tools/edition.py --check
python3 -m unittest discover -s tests -v
```
