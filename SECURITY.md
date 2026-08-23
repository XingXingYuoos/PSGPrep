# Security and privacy

Please report a security or privacy issue privately through GitHub's security advisory interface. Do not attach PSG, annotations, clinical tables, credentials, access agreements, or real participant identifiers to a public issue.

SleepKit PSG never needs network access at runtime. It does not upload source data or telemetry. `--hash-ids` pseudonymizes output IDs with an HMAC salt file; keep that salt outside the repository and output directory. Pseudonymization is not anonymization, and users remain responsible for their ethics, consent, data-use, and disclosure obligations.

Supported security fixes target the latest release. Dataset-specific scientific disagreements should use a normal issue without including controlled data.
