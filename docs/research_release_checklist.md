# Zenodo and JOSS preparation

This is a preparation checklist. No DOI, ORCID, affiliation, funder, or documentation domain has been supplied, so none is invented in `CITATION.cff` or this document.

## Information the maintainer must provide

- Confirmed author list and order.
- ORCID for each author who wants one recorded.
- Affiliations and any funder or grant identifiers.
- Stable documentation URL, if a documentation site is deployed.
- Zenodo DOI after the first archive is minted.
- Corresponding author and contact details for a journal submission.

## Zenodo

1. Sign in to Zenodo with the GitHub account that controls this repository.
2. Enable the repository in the Zenodo GitHub integration.
3. Review title, creators, description, license, keywords, related identifiers, and access rights before creating a release archive.
4. Publish a GitHub release only after its tag, CI, wheel, sdist, and hashes pass the release gate.
5. Confirm Zenodo ingested that exact tag and attached the expected source archive.
6. Add the minted version DOI and concept DOI to release notes and documentation according to Zenodo's guidance.
7. Add the DOI to `CITATION.cff`, rerun its validator, and include the metadata update in the next release rather than rewriting a published tag.

Start with the [Zenodo documentation](https://help.zenodo.org/docs/) and [GitHub archival citation guide](https://docs.github.com/en/repositories/archiving-a-github-repository/referencing-and-citing-content).

## JOSS

1. Confirm that the software has a research use case, substantive scholarly contribution, and an eligible open-source history.
2. Add a concise `paper.md` and bibliography that describe the problem, implementation, research use, validation boundary, and related work.
3. Identify every author contribution and obtain ORCIDs and affiliations directly from the authors.
4. Ensure installation, demo, public-data tutorial, API documentation, tests, contribution guide, license, and archival DOI are public and stable.
5. Report software tests separately from dataset-specific and scientific validation. Do not turn the 18 one-record smoke tests into a full-dataset claim.
6. Cite original datasets and methods rather than presenting their work as part of this package.
7. Review the current [JOSS submission requirements](https://joss.readthedocs.io/en/latest/submitting.html) immediately before submission because journal policy can change.

## Not yet complete

- DOI: user must provide after Zenodo minting.
- ORCID: user must provide.
- Formal documentation URL: user must provide after deployment.
- Co-authors, affiliations, and funding: user must confirm.
- JOSS paper and bibliography: not drafted in this candidate.
