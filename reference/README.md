# Reference pages

The guides, methods, claims, corrections and citation pages are built from this folder. Text lives in `pages/`, and the claims, named comparisons, data sets and references live in the JSON files.

```bash
python3 reference/build.py          # write docs/
python3 reference/build.py --check  # what the site build runs
```

The check fails when a page is out of date, a theorem name is missing from its Lean file, a headline figure no longer matches the released data, or a link is broken. If a figure changed on purpose, update `claims.json` and add a dated line to the change log in `pages/corrections.html`.

## Rules for entries

1. IDs are permanent. Do not reuse one, even after a withdrawal.
2. A comparison that names a paper needs ordinary explanations, the records that would settle it, the notice status and a route to reply. Use the DOI, never author names.
3. A theorem needs its assumptions, a case that meets it, a case that breaks it and credit to earlier work.
4. State what a figure cannot show.

## Making a release that can be cited

1. Set the same version in `CITATION.cff`, `codemeta.json` and `lakefile.toml`, and add `date-released` to `CITATION.cff`.
2. The maintainer turns on the repository in their own archive account, such as Zenodo. Zenodo reads `.zenodo.json`.
3. The maintainer publishes a GitHub release. The archive then stores a copy and registers a DOI.
4. Add the DOI to `CITATION.cff` and `pages/cite.html`, and replace the note that says there is none.
