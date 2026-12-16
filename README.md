# TfL Data Pipeline

A small end-to-end data engineering project for tracking London Underground
service status. It fetches live data from the TfL API, stores timestamped
snapshots in PostgreSQL, transforms them with dbt, and displays the latest
status in a Streamlit dashboard.

## What it does

- **Extracts** Underground line status from the public TfL API.
- **Loads** each fetch into an append-only PostgreSQL table.
- **Transforms** raw records into a cleaned staging view and a latest-status
  table with dbt.
- **Displays** service status, disruption details, and the last update time in
  a dashboard.
- **Refreshes** the data and rebuilds the dbt model from the dashboard.

## Data flow

```text
TfL API -> Python ingestion -> PostgreSQL -> dbt models -> Streamlit dashboard
```

The raw table keeps a history of ingestions. The dbt mart selects the most
recent record for each line.

## Requirements

- Python 3.10 or newer
- Docker Desktop (or another Docker Compose-compatible installation)
- Internet access to reach the TfL API

## Get started

From the project root, create a virtual environment, install dependencies,
configure the local environment file, and start PostgreSQL:

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

cp .env.example .env
docker compose up -d postgres
```

Check that PostgreSQL is running and healthy:

```bash
docker compose ps
```

The default PostgreSQL connection is for local development. If you change the
database settings, keep the values in `.env`, `docker-compose.yml`, and
`tfl_dbt/profiles.yml` aligned.

## Run the pipeline

Fetch the current status and append it to `public.raw_tfl_status`:

```bash
python injest_data.py
```

Build and test the dbt models:

```bash
cd tfl_dbt
../venv/bin/dbt debug --profiles-dir .
../venv/bin/dbt run --profiles-dir .
../venv/bin/dbt test --profiles-dir .
cd ..
```

`dbt debug` checks the database connection. `dbt test` runs the tests declared
for the staging and mart models.

## Launch the dashboard

With PostgreSQL running and the dbt models built, start Streamlit from the
project root:

```bash
./venv/bin/streamlit run dashboard.py
```

Open the local URL printed by Streamlit (usually
<http://localhost:8501>). Select **Refresh TfL data** to fetch a new snapshot
and rebuild the dbt models.

## Data models

| Relation | Description |
| --- | --- |
| `public.raw_tfl_status` | Append-only TfL status snapshots written by Python |
| `dbt_transforms.stg_tfl_status` | Cleaned staging view with a normalized line ID |
| `dbt_transforms.latest_tfl_status` | Latest status and disruption details for each line |

You can inspect the latest results with:

```bash
docker compose exec postgres psql -U tfl_user -d tfl_db \
  -c "TABLE dbt_transforms.latest_tfl_status;"
```

## Configuration

Copy `.env.example` to `.env`. The Python ingestion scripts load values from
this file. `TFL_API_URL` can be set to change the API endpoint. The local
database defaults are:

| Variable | Default |
| --- | --- |
| `POSTGRES_HOST` | `localhost` |
| `POSTGRES_PORT` | `5432` |
| `POSTGRES_DB` | `tfl_db` |
| `POSTGRES_USER` | `tfl_user` |
| `POSTGRES_PASSWORD` | `tfl_password` |

These are development defaults, not production credentials. Do not commit your
`.env` file.

## Extraction-only example

To print the current line names and statuses without loading them into the
database:

```bash
python extract_load.py
```

## Project layout

```text
.
├── dashboard.py          # Streamlit dashboard
├── injest_data.py        # Fetches TfL data and loads PostgreSQL
├── extract_load.py       # Extraction-only example
├── docker-compose.yml    # Local PostgreSQL service
├── requirements.txt      # Python dependencies
└── tfl_dbt/
    ├── models/
    │   ├── staging/      # Source definition and cleaned view
    │   └── marts/        # Latest status per line
    └── profiles.yml      # Local dbt/PostgreSQL connection
```
