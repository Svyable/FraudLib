# Reference pages

The guides, methods, claims, corrections and citation pages are built from this folder. Text lives in `pages/`, and the claims, named comparisons, data sets and references live in the JSON files.

```bash
python3 reference/build.py          # write docs/
python3 reference/build.py --check  # what the site build runs
```

The check fails when a page is out of date, a theorem name is missing from its Lean file, a headline figure no longer matches the released data, or a link is broken. If a figure changed on purpose, update `claims.json` and add a dated line to the change log in `pages/corrections.html`.

## Rules for entries

1. IDs are permanent. Do not reuse one, even after a withdrawal.
2. A page that questions a named paper needs an entry in `cases.json`: what was seen, ordinary explanations, the records that would settle it and the notice status. The build adds the route to reply. Use the DOI, never author names.
3. Give each entry a `state` of `open`, `explained` or `corrected`. Papers named by a public authority go in `records`, in the authority's terms. Only a document from that authority puts a paper there.
4. A theorem needs its assumptions, a case that meets it, a case that breaks it and credit to earlier work.
5. State what a figure cannot show.

## Making a release that can be cited

1. Set the same version in `CITATION.cff`, `codemeta.json` and `lakefile.toml`, and add `date-released` to `CITATION.cff`.
2. The maintainer turns on the repository in their own archive account, such as Zenodo. Zenodo reads `.zenodo.json`.
3. Write the notes in `releases/`, with a list of every paper the release would name. An archive is meant to be permanent, so decide what belongs in it first. Zenodo lets an owner delete a record for 30 days; after that only in cases such as copyright or personal data.
4. The maintainer publishes a GitHub release. The archive then stores a copy and registers a DOI.
5. Add the DOI to `CITATION.cff` and `pages/cite.html`, and replace the note that says there is none.
