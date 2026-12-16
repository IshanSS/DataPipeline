import os
from urllib.parse import quote_plus

import pandas as pd
import requests
from dotenv import load_dotenv
from sqlalchemy import create_engine, text


load_dotenv()

TFL_API_URL = os.getenv(
    "TFL_API_URL",
    "https://api.tfl.gov.uk/Line/Mode/tube/Status",
)


def fetch_statuses() -> list[dict]:
    response = requests.get(TFL_API_URL, timeout=30)
    response.raise_for_status()
    return response.json()


def build_dataframe(payload: list[dict]) -> pd.DataFrame:
    records = []
    ingested_at = pd.Timestamp.now(tz="UTC")

    for line in payload:
        statuses = line.get("lineStatuses", [])
        first_status = statuses[0] if statuses else {}
        records.append(
            {
                "line_name": line.get("name"),
                "status_description": first_status.get(
                    "statusSeverityDescription",
                    "Unknown",
                ),
                "disruption_reason": first_status.get(
                    "reason",
                    "No disruption reported",
                ),
                "ingested_at": ingested_at,
            }
        )

    if not records:
        raise RuntimeError("The TfL API returned no tube status records")

    return pd.DataFrame(records)


def create_database_engine():
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    database = os.getenv("POSTGRES_DB", "tfl_db")
    user = os.getenv("POSTGRES_USER", "tfl_user")
    password = quote_plus(os.getenv("POSTGRES_PASSWORD", "tfl_password"))
    url = f"postgresql://{user}:{password}@{host}:{port}/{database}"
    return create_engine(url)


def main() -> None:
    payload = fetch_statuses()
    dataframe = build_dataframe(payload)
    engine = create_database_engine()

    with engine.begin() as connection:
        dataframe.to_sql(
            "raw_tfl_status",
            con=connection,
            if_exists="append",
            index=False,
        )
        count = connection.execute(
            text("SELECT COUNT(*) FROM raw_tfl_status")
        ).scalar_one()

    print(f"Ingested {len(dataframe)} TfL line statuses")
    print(f"Total rows in raw_tfl_status: {count}")


if __name__ == "__main__":
    main()