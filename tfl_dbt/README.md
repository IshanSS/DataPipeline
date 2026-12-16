# dbt transformations

This dbt project transforms TfL Underground status snapshots stored in
PostgreSQL.

## Models

- `models/staging/stg_tfl_status.sql` cleans the raw records and normalizes
  line IDs.
- `models/marts/latest_tfl_status.sql` selects the latest status for each
  line.

## Run dbt

From the project root, after starting PostgreSQL and loading data:

```bash
cd tfl_dbt
../venv/bin/dbt debug --profiles-dir .
../venv/bin/dbt run --profiles-dir .
../venv/bin/dbt test --profiles-dir .
```

For complete setup and dashboard instructions, see the
[project README](../README.md).
