# Open investigation · Award and notice timing

[Interactive report](https://svyable.github.io/FraudLib/award-timing.html) · [Download results](https://svyable.github.io/FraudLib/award-timing.json) · [Global sensitivity](https://svyable.github.io/FraudLib/sensitivity.html)

**Five links, four application IDs.** Adding the five amounts yields $4,707,968. The unique records total $4,138,826. NIH application 9934527 occurs twice. Its notice on 20 September 2019 follows one linked retraction and precedes the other. Neither the project pointer nor the relative date establishes paper-level spending, actual disbursement, wrongdoing or financial loss.

The federal reference analysis is separate. None of the 322 candidate article PMIDs occurs among the 12,108 distinct PMIDs in the wider NIH sample. A paper can be cited as a source of material, background or an example. Read each finding and any amendments before drawing conclusions. The project publishes verifiable bibliographic relationships, with no classification of people.

## Rebuild

From the repository root with Python 3.11+ and Node 22 run

    bash observatory/economics/verify.sh
    python3 -m http.server 8000 -d docs

Open [the local report](http://localhost:8000/award-timing.html). This regenerates the sensitivity JSON, award timing JSON and HTML from pinned local inputs. Use Python with assertions enabled. The Pages build runs the same checks. The tests cover 1,800 small populations, 440 country scenarios, independent count checks and duplicate amounts. The program verifies arithmetic and stored relationships. It does not independently adjudicate source assertions.

## Evidence register

[references.json](references.json) is a compact projection of public index records from the 29 December 2026 review. It excludes working notes, correspondence and personal identifiers for investigators. The frozen [observatory data](../../docs/observatory-data.gz) supplies the wider NIH index, applications, health sciences catalog and OpenAlex snapshot. See [collection details](../README.md).

| Field | Meaning |
|---|---|
| federal | Federal publication PMID mapped to GovInfo URL, linked correction PMID string and captured document SHA-256 |
| articles | Original PMID mapped to DOI, federal reference PMIDs, PubMed ErratumIn targets and RetractionIn targets |
| shared | Article PMID, federal publication PMID and shared normalized NIH project core. Matching requires the activity code, institute and six-digit serial. The code can occur anywhere in the notice. |
| excluded | Retraction Watch IDs excluded for conflicting article and notice roles |

The original review matched federal findings titles by volume, issue and full printed page range. Reciprocal PubMed comment links produced candidate references after excluding notice targets. The register preserves selected fields, not complete journal histories. To check a relationship, open the original and notice records in [PubMed](https://pubmed.ncbi.nlm.nih.gov/), then inspect the specific GovInfo document and any amendments. Shared code extraction and the upstream selection require source review beyond the offline replay.

[Submit a correction](https://github.com/Svyable/FraudLib/issues/new) with the dataset version, record identifier, disputed field and authoritative source. Keep allegations, contact details and confidential information out of issues. Record changes in a new revision so earlier analyses remain reproducible.

## Interpretation

The broader NIH index maps publications to project cores and application pointers. Filter matching original PMIDs first. Apply the date test per link, then take the union by application ID. A single application can appear on both sides of different notices. For date groups A and B, the sum of their distinct amounts exceeds the union by exactly the amount of A intersect B. The three amounts here are USD 998,817, USD 3,709,151 and USD 4,138,826. Their overlap is USD 569,142. Amounts describe the application record only. The snapshot gives no paper allocation, disbursement history or recoverable losses.

For timing, require a matching Retraction Watch original PMID and PubMed RetractionIn or ErratumIn target PMID. Exclude self-links, quarantined catalog rows and conflicting nonempty original DOIs. This retains 98 of 101 candidate retraction rows and 7 of 10 correction rows. The 98 retraction records generate 101 pairs because a paper can reference more than one federal document. Dates are catalog event date minus Federal Register publication date. The 41 nonnegative retraction intervals have median 132 days, conditional on this selection. No inference about unobserved events or editorial performance follows. The source record may refer to other research or materials. Match the actual language of any finding before interpreting it.

For the sensitivity scenarios require both the original DOI and corresponding catalog row on an indexed work. Remove flags hypothetically, holding publications fixed. For each specialty let n,m denote selected and reference counts, k,h their flagged counts and s the number in the scenario. Enumerate the possible split of s across the two groups. The matched gap changes by −l + (s−l)n/m for l selected removals. It decreases with l. Therefore the lower endpoint uses min(k,s) selected removals and the upper uses max(0,s−h). Sum before scaling by 10,000 divided by the selected cohort size. These marginal bounds ignore all additional affiliation information. They do not imply a particular grant or notice belongs to the chosen country.

Data credits include NIH RePORTER, OpenAlex, NLM PubMed, GovInfo and the Center for Scientific Integrity / Crossref Retraction Watch snapshot 8dba7893f97ff393b4920bb56395bc2cc54d3306. Source dates, identifiers and original hashes are retained in the input releases. Review fields and amendments directly before relying on any case-level interpretation.
