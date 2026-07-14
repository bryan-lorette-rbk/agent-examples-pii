import csv
import os
from pathlib import Path
from dotenv import load_dotenv

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from data.pii.model import Base, Person



load_dotenv()  # Load environment variables from .env file
DEFAULT_DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql+psycopg://postgres:MyDbPassword@localhost:5432/pii_demo")

CSV_PATH = Path(__file__).parent / "sample-pii-data.csv"


def load_csv(engine, csv_path: Path) -> int:
    """Load CSV rows into the persons table, skipping existing IDs.

    Returns the number of new rows inserted.
    """
    Base.metadata.create_all(engine)

    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    inserted = 0
    with Session(engine) as session:
        for row in rows:
            exists = session.scalar(select(Person).where(Person.id == row["id"]))
            if exists:
                continue
            session.add(Person(**row))
            inserted += 1
        session.commit()

    return inserted


def main():
    database_url = os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
    engine = create_engine(database_url)
    count = load_csv(engine, CSV_PATH)
    print(f"Loaded {count} new rows into persons table.")


if __name__ == "__main__":
    main()
