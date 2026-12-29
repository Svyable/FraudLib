# Swiss National Science Foundation

Swiss National Science Foundation (SNSF), [SNSF Data Portal](https://data.snf.ch/datasets), Grants, Persons and Output data – Scientific publications. Swiss data © SNSF, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). FraudLib filtered, joined and normalized these data. SNSF has neither confirmed nor validated these results. The Swiss adaptation remains under CC BY-SA 4.0. Retain attribution and the license on redistribution. Consult the [open data policy](https://data.snf.ch/about/open-data-policy) and [field definitions](https://data.snf.ch/about/documentation).

## Daily refresh

Use Python 3.11+ and curl. Three official CSV exports (~364 MB combined in December 2026) are fetched into temporary storage. The collector requires matching Last-Modified dates, validates available file sizes and records byte digests, access times and the source date in each release. Interruptions or incomplete lead matches abort the run. Only the public projection belongs in Pages.

```sh
python3 refresh.py --public --out /tmp/snsf.json
python3 -B -m unittest discover -s .
```

A private replay can use `--freeze PATH` to retain all three exports and their HTTP headers, followed by `--replay PATH` on a second run. Omitting `--public` produces named project roles, title fields and institution units. Never commit the named graph or raw downloads.

## Scope and joins

Include Swiss-hosted SNSF Projects, Programmes and Careers in Biomedical and Clinical Sciences or Health Sciences, with a decision year since 2018 and an identifiable research institution. Require a positive approved amount (AmountGrantedAllSets, nominal CHF), which can change with revisions. This amount describes the whole award. Neither the paper nor any individual receives an attributed share here.

Join by exact GrantNumber across all exports. Retain published, peer-reviewed original journal articles and reviews reported for these projects, with DOI and publication year no earlier than the project start year, during the export year and two previous years. Use at most 1,000 highest qualifying grant numbers with such outputs. Deduplicate each grant–DOI pair after normalizing DOI case and prefixes. A paper can link to multiple grants. Journal values are source labels and may contain variants. These are project-reported outputs, without an independent check of every publisher acknowledgement.

Match applicants through explicit responsible-applicant and co-applicant project lists, requiring one matching responsible applicant. A role is not evidence of authorship. The public view uses snapshot-local role identifiers, no investigator names, private titles or ORCIDs, and only explicitly reviewed institute labels. The recipient key is the exact source institution label. Grant identifiers and DOI links can identify people at source. Do not infer misconduct from any connection.

## Dated spot check

For 29 December 2026, 616 awards connected to 2,055 unique DOIs through 2,243 award–DOI incidences. Approved values were CHF 471,232,199.00. The University of Basel's [SNSF 202029](https://data.snf.ch/grants/grant/202029) lists the Laboratory of Cancer Immunology and CHF 920,689. The project output [10.1172/jci177460](https://doi.org/10.1172/jci177460) also has [Crossref metadata](https://api.crossref.org/works/10.1172/jci177460) reporting the SNSF award PZ00P3_202029. The independent confirmation concerns the reference only.
