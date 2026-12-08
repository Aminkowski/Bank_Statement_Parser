# Bank Statement Parser

A Python tool that extracts transaction records and account metadata from RBC credit card PDF statements into structured CSVs, verifying every parsed statement against an accounting balance-reconciliation invariant (`Previous Balance + Sum(Transactions) == New Balance`).

## Overview
- **PDF Extraction & Parsing (`RBC_Statement_to_CSV.py`):** Extracts raw text via `pdfminer.six`, parses transaction line items (dates, merchant descriptions, amounts) alongside statement summary fields, and validates parsed totals against the statement's reported opening/closing balances before exporting.
- **Batch Processing (`Statements_to_CSVs.py`):** Walks directories of statement PDFs, converts them in batch, and reports execution timing and reconciliation checks.
- **Branch Structure:**
  - `artisanal-legacy`: Original standalone prototype preserved as a baseline.
  - `categorization-feature`: Active refactoring branch improving directory/CLI handling, schema structure, and rule/model-based transaction categorization.

## Current Status & Roadmap
- [x] Core PDF text extraction and line-item parsing for RBC credit card statements
- [x] Automated balance reconciliation check (`Initial Balance + Net Deltas == Closing Balance`)
- [x] CLI & non-relative path configuration (`pathlib` / `argparse`)
- [ ] Multi-tier transaction categorization (deterministic merchant rules -> historical labels -> lightweight ML fallback) and SQLite persistence
