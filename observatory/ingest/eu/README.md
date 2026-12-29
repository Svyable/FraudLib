# European Commission · Horizon Europe health projects

Run with Python 3.11+ and curl. Only the public projection is intended for deployment.

```sh
python3 -B refresh.py --public --out /tmp/eu.json
python3 -B -m unittest discover -v
```

The collector downloads [projects](https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip) and [publications](https://cordis.europa.eu/data/cordis-HORIZONprojectPublications-csv.zip) from [CORDIS](https://cordis.europa.eu/projects). European Union data, selected and normalized by FraudLib. See the [reuse notice](https://cordis.europa.eu/about/legal/en). The two archives totalled 53,209,934 bytes on 29 December 2026. The collector records the response SHA-256, byte length, collection run time and ZIP member date. Updates follow the EC release schedule. A daily poll can return the same data. To replay a capture, save the two ZIP files as `he` and `hepp` in a directory and pass that directory to `--replay`. The publication year filter uses the UTC run year.

Projects must be signed or closed, have a positive maximum contribution and valid dates, and carry a medical and health sciences subfield in EuroSciVoc. This tags the project. Individual outputs can span other fields. Match by project ID and acronym, keep a unique continuing coordinator and use its reported organization ID. Countries refer to coordinator locations. UK and EL are rendered as GB and GR. Country names use a fixed mapping with fallback to the source code. Roles, author names, investigator identities and lab memberships are never inferred. Private runs add raw project and output titles.

Count one consortium-wide maximum EU commitment per project from `project.csv` field `ecMaxContribution`. The separate coordinator value uses `organization.csv` field `netEcContribution`, net of linked third parties, if present and within the maximum. Both use nominal euros. Never add them together. Neither figure describes realized spending, personal payments or the cost of a paper.

Only CORDIS records labelled peer reviewed articles with a journal, nonempty ISSN, acceptable DOI syntax and a reported year from the project start year through this year are eligible. Common preprint and repository prefixes are screened out. Duplicate project–DOI pairs are counted once. Conflicting year, journal or ISSN within a pair excludes that pair. Structurally malformed rows are skipped, and over 250 in any input file aborts the run. Journal and year labels are source-reported. Journal labels can contain spelling variants or misplaced metadata. An exact DOI in the register does not independently establish the publication version, peer-review status or funding acknowledgment.

The 29 December 2026 run matched 1,803 projects, 685 coordinator IDs, 36 countries, 9,823 links and 9,553 distinct DOI strings. The total project commitment was EUR 5,548,851,050.82. The included coordinator net contributions totalled EUR 2,281,853,898.89. [Project 101041331](https://cordis.europa.eu/project/id/101041331) illustrates the distinction. Its EUR 1,500,000 project includes EUR 121,875 for the Leiden coordinator. The [reported outputs](https://cordis.europa.eu/project/id/101041331/results) include DOI 10.1016/j.mad.2024.111926. These data do not establish misconduct.
