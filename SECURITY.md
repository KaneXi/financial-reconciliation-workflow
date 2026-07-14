# Security and Privacy

## Reporting a concern

Do not attach sensitive records to an issue or support request. Describe the problem with synthetic examples only.

## Repository controls

- Run `python -m src.cli privacy-scan` before publication.
- Run `python -m src.cli english-scan` before publication.
- Do not commit logs, caches, temporary files, office metadata, hidden worksheets, embedded images, notebooks, or local paths.
- Do not replace the synthetic generator with a masking or perturbation process.
- Treat scanner findings as blocking until reviewed and resolved.

## Secrets

This project does not require credentials or network access. Never add tokens, passwords, private keys, or service credentials.

