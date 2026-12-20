# AI Usage

## Tools used

- GitHub Copilot / Copilot SDK was used for code generation, dataset inspection, implementation review and test development.

## Assistance

AI helped:

- draft the modular Python structure;
- inspect CSV schemas and relationships;
- implement cleaned data pipelines;
- draft SQLite schema and seeding;
- implement prioritization and Haversine calculations;
- draft Streamlit views and tests;
- prepare run and data-quality documentation.

## Review

Generated code was reviewed and executed locally. CSV relationships, test results and Streamlit startup were checked. The source-data and database tests passed.

## Example of a corrected issue

An initial PowerShell copy command used comma-separated arguments incorrectly and attempted to copy a file onto itself. The failure was detected from the command output and corrected to explicit `Copy-Item` calls with `-Destination` before copying the CSV files into `data/`.

AI-generated assumptions were not accepted when source data was insufficient: outlet-to-BDM assignment is not inferred from towns, and missing billing or visit fields are not filled as facts.

## Verification performed

- Python compilation and pytest execution
- Streamlit AppTest smoke execution
- HTTP startup check
- SQLite schema/source-seed and application visit/follow-up workflow tests
- Review of source-data relationships and explicit unsupported-assignment handling
