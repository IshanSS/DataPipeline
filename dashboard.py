import subprocess
import sys
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from injest_data import create_database_engine, main as ingest_data


ROOT_DIR = Path(__file__).resolve().parent
DBT_DIR = ROOT_DIR / "tfl_dbt"
DBT_COMMAND = Path(sys.executable).parent / "dbt"

st.set_page_config(
    page_title="London Underground Status",
    page_icon="🚇",
    layout="wide",
)

st.title("London Underground status")
st.caption("Live TfL line status, loaded into PostgreSQL and transformed with dbt.")

if st.button("Refresh TfL data", type="primary"):
    try:
        with st.spinner("Fetching TfL status and rebuilding the dashboard data..."):
            ingest_data()
            subprocess.run(
                [str(DBT_COMMAND), "run", "--profiles-dir", "."],
                cwd=DBT_DIR,
                check=True,
                capture_output=True,
                text=True,
            )
    except subprocess.CalledProcessError as error:
        st.error("dbt could not rebuild the dashboard models.")
        st.code(error.stdout or error.stderr or str(error))
    except (
        requests.RequestException,
        SQLAlchemyError,
        RuntimeError,
        ValueError,
    ) as error:
        st.error(f"Could not refresh the data: {error}")
    else:
        st.success("TfL data refreshed.")

engine = create_database_engine()
try:
    with engine.connect() as connection:
        statuses = pd.read_sql(
            text(
                """
                SELECT line_id, line_name, status_description,
                       disruption_reason, ingested_at
                FROM dbt_transforms.latest_tfl_status
                ORDER BY line_name
                """
            ),
            connection,
        )
except SQLAlchemyError as error:
    st.error("Could not read the dbt results. Check that PostgreSQL is running and dbt has run.")
    st.code(str(error))
    st.stop()

if statuses.empty:
    st.info("No TfL status data is available yet. Select “Refresh TfL data” to load it.")
    st.stop()

good_service = statuses["status_description"].eq("Good Service")
good_count = int(good_service.sum())
disrupted_count = int((~good_service).sum())

latest_update = pd.to_datetime(statuses["ingested_at"], utc=True).max()
st.caption(f"Last updated: {latest_update.strftime('%d %b %Y, %H:%M UTC')}")

metric_columns = st.columns(3)
metric_columns[0].metric("Tube lines", len(statuses))
metric_columns[1].metric("Good service", good_count)
metric_columns[2].metric("Disrupted", disrupted_count)

left_column, right_column = st.columns([1, 2])
with left_column:
    st.subheader("Status overview")
    status_counts = (
        statuses["status_description"]
        .value_counts()
        .rename_axis("Status")
        .to_frame("Lines")
    )
    st.bar_chart(status_counts, horizontal=True, color="#0b7a53")

with right_column:
    st.subheader("Line-by-line status")
    line_columns = st.columns(3)
    for index, row in statuses.iterrows():
        with line_columns[index % len(line_columns)]:
            with st.container(border=True):
                st.markdown(f"**{row['line_name']}**")
                description = row["status_description"] or "Unknown"
                if description == "Good Service":
                    badge_color = "green"
                elif any(
                    word in description.lower()
                    for word in ("severe", "suspend", "closed")
                ):
                    badge_color = "red"
                elif "delay" in description.lower():
                    badge_color = "orange"
                else:
                    badge_color = "gray"
                st.badge(description, color=badge_color)

                reason = row["disruption_reason"]
                if not good_service.loc[index] and pd.notna(reason):
                    if reason != "No disruption reported":
                        st.caption(str(reason))

with st.expander("View status data"):
    st.dataframe(
        statuses[
            [
                "line_name",
                "status_description",
                "disruption_reason",
                "ingested_at",
            ]
        ],
        hide_index=True,
        width="stretch",
    )
