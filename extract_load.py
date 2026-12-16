import os

import pandas as pd
import requests
from dotenv import load_dotenv


load_dotenv()

TFL_API_URL = os.getenv(
    "TFL_API_URL",
    "https://api.tfl.gov.uk/Line/Mode/tube/Status",
)


def main() -> None:
    response = requests.get(TFL_API_URL, timeout=30)
    response.raise_for_status()

    parsed_data = []
    for line in response.json():
        statuses = line.get("lineStatuses", [])
        status_description = (
            statuses[0].get("statusSeverityDescription")
            if statuses
            else "Unknown"
        )
        parsed_data.append(
            {
                "Line": line.get("name"),
                "Status": status_description,
            }
        )

    print(pd.DataFrame(parsed_data).to_string(index=False))


if __name__ == "__main__":
    main()