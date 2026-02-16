# Database Setup Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Create a self-contained Postgres database setup with schema and CSV loader for the PII Agent demo.

**Architecture:** Docker Compose provisions Postgres 16. SQLAlchemy defines a flat `persons` table matching the CSV. A Python script loads the CSV idempotently.

**Tech Stack:** Python 3.12, SQLAlchemy, psycopg v3, Docker Compose, pytest

---

### Task 1: Dependencies and Docker Compose

**Files:**
- Create: `data/requirements.txt`
- Create: `data/docker-compose.yml`

**Step 1: Create requirements.txt**

```
sqlalchemy
psycopg[binary]
pytest
```

**Step 2: Create docker-compose.yml**

```yaml
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_USER: pii_user
      POSTGRES_PASSWORD: pii_password
      POSTGRES_DB: pii_demo
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data

volumes:
  pgdata:
```

**Step 3: Install dependencies**

Run: `cd /Users/blorette/Code/agents/pii-agent && uv pip install -r data/requirements.txt`
Expected: Successfully installed sqlalchemy, psycopg, pytest

**Step 4: Start Postgres**

Run: `docker compose -f data/docker-compose.yml up -d`
Expected: Container starts, port 5432 available

**Step 5: Verify Postgres is reachable**

Run: `docker compose -f data/docker-compose.yml exec postgres pg_isready -U pii_user -d pii_demo`
Expected: `pii_demo - accepting connections`

**Step 6: Commit**

```bash
git add data/requirements.txt data/docker-compose.yml
git commit -m "feat: add docker-compose and dependencies for database setup"
```

---

### Task 2: SQLAlchemy Model

**Files:**
- Modify: `data/model.py`
- Create: `data/tests/test_model.py`

**Step 1: Write the failing test**

Create `data/tests/__init__.py` (empty) and `data/tests/test_model.py`:

```python
from sqlalchemy import create_engine, inspect
from data.model import Base, Person


def test_person_table_columns():
    """Verify the Person model defines all expected columns."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    inspector = inspect(engine)
    columns = {col["name"] for col in inspector.get_columns("persons")}
    expected = {
        "id", "gender", "birthdate", "maiden_name", "lname", "fname",
        "address", "city", "state", "zip", "phone", "email",
        "cc_type", "cc_number", "cc_cvc", "cc_expiredate",
    }
    assert columns == expected


def test_person_primary_key():
    """Verify id is the primary key."""
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    inspector = inspect(engine)
    pk = inspector.get_pk_constraint("persons")
    assert pk["constrained_columns"] == ["id"]
```

**Step 2: Run test to verify it fails**

Run: `cd /Users/blorette/Code/agents/pii-agent && python -m pytest data/tests/test_model.py -v`
Expected: FAIL — `ImportError: cannot import name 'Base' from 'data.model'`

**Step 3: Write the model**

In `data/model.py`:

```python
from sqlalchemy import String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Person(Base):
    __tablename__ = "persons"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    gender: Mapped[str] = mapped_column(String)
    birthdate: Mapped[str] = mapped_column(String)
    maiden_name: Mapped[str] = mapped_column(String)
    lname: Mapped[str] = mapped_column(String)
    fname: Mapped[str] = mapped_column(String)
    address: Mapped[str] = mapped_column(String)
    city: Mapped[str] = mapped_column(String)
    state: Mapped[str] = mapped_column(String)
    zip: Mapped[str] = mapped_column(String)
    phone: Mapped[str] = mapped_column(String)
    email: Mapped[str] = mapped_column(String)
    cc_type: Mapped[str] = mapped_column(String)
    cc_number: Mapped[str] = mapped_column(String)
    cc_cvc: Mapped[str] = mapped_column(String)
    cc_expiredate: Mapped[str] = mapped_column(String)
```

**Step 4: Create `data/__init__.py`**

Create empty `data/__init__.py` so `data.model` is importable as a package.

**Step 5: Run tests to verify they pass**

Run: `cd /Users/blorette/Code/agents/pii-agent && python -m pytest data/tests/test_model.py -v`
Expected: 2 passed

**Step 6: Commit**

```bash
git add data/model.py data/__init__.py data/tests/
git commit -m "feat: add SQLAlchemy Person model for persons table"
```

---

### Task 3: CSV Load Script

**Files:**
- Create: `data/load_csv.py`
- Create: `data/tests/test_load_csv.py`

**Step 1: Write failing tests**

In `data/tests/test_load_csv.py`:

```python
import csv
import io
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from data.model import Base, Person
from data.load_csv import load_csv

SAMPLE_CSV = """id,gender,birthdate,maiden_name,lname,fname,address,city,state,zip,phone,email,cc_type,cc_number,cc_cvc,cc_expiredate
172-32-1176,m,1958/04/21,Smith,White,Johnson,10932 Bigge Rd,Menlo Park,CA,94025,408 496-7223,jwhite@domain.com,m,5270 4267 6450 5516,123,2010/06/25
514-14-8905,f,1944/12/22,Amaker,Borden,Ashley,4469 Sherman Street,Goff,KS,66428,785-939-6046,aborden@domain.com,m,5370 4638 8881 3020,713,2011/02/01"""


def _make_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    return engine


def test_load_csv_inserts_rows():
    engine = _make_engine()
    csv_path = Path(__file__).parent / "_test_sample.csv"
    csv_path.write_text(SAMPLE_CSV)
    try:
        count = load_csv(engine, csv_path)
        assert count == 2
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Person)) == 2
    finally:
        csv_path.unlink()


def test_load_csv_is_idempotent():
    engine = _make_engine()
    csv_path = Path(__file__).parent / "_test_sample.csv"
    csv_path.write_text(SAMPLE_CSV)
    try:
        load_csv(engine, csv_path)
        count = load_csv(engine, csv_path)
        assert count == 0  # no new rows on second run
        with Session(engine) as session:
            assert session.scalar(select(func.count()).select_from(Person)) == 2
    finally:
        csv_path.unlink()


def test_load_csv_maps_fields_correctly():
    engine = _make_engine()
    csv_path = Path(__file__).parent / "_test_sample.csv"
    csv_path.write_text(SAMPLE_CSV)
    try:
        load_csv(engine, csv_path)
        with Session(engine) as session:
            person = session.get(Person, "172-32-1176")
            assert person.fname == "Johnson"
            assert person.lname == "White"
            assert person.email == "jwhite@domain.com"
            assert person.cc_number == "5270 4267 6450 5516"
    finally:
        csv_path.unlink()
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/blorette/Code/agents/pii-agent && python -m pytest data/tests/test_load_csv.py -v`
Expected: FAIL — `ImportError: cannot import name 'load_csv'`

**Step 3: Implement load_csv.py**

```python
import csv
import os
from pathlib import Path

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from data.model import Base, Person

DEFAULT_DATABASE_URL = "postgresql+psycopg://pii_user:pii_password@localhost:5432/pii_demo"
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
```

**Step 4: Run tests to verify they pass**

Run: `cd /Users/blorette/Code/agents/pii-agent && python -m pytest data/tests/test_load_csv.py -v`
Expected: 3 passed

**Step 5: Commit**

```bash
git add data/load_csv.py data/tests/test_load_csv.py
git commit -m "feat: add CSV loader script with idempotent insert"
```

---

### Task 4: End-to-End Verification

**Step 1: Ensure Postgres is running**

Run: `docker compose -f /Users/blorette/Code/agents/pii-agent/data/docker-compose.yml up -d`

**Step 2: Run the loader against real Postgres**

Run: `cd /Users/blorette/Code/agents/pii-agent && python -m data.load_csv`
Expected: `Loaded 30 new rows into persons table.`

**Step 3: Verify data in Postgres**

Run: `docker compose -f /Users/blorette/Code/agents/pii-agent/data/docker-compose.yml exec postgres psql -U pii_user -d pii_demo -c "SELECT count(*) FROM persons;"`
Expected: `30`

**Step 4: Run loader again to verify idempotency**

Run: `cd /Users/blorette/Code/agents/pii-agent && python -m data.load_csv`
Expected: `Loaded 0 new rows into persons table.`

**Step 5: Run full test suite**

Run: `cd /Users/blorette/Code/agents/pii-agent && python -m pytest data/tests/ -v`
Expected: 5 passed

**Step 6: Commit**

No new files — this task is verification only.

---

### Task 5: Update CLAUDE.md

**Files:**
- Modify: `CLAUDE.md`

**Step 1: Update CLAUDE.md with database setup commands**

Add the database commands section to reflect the new tooling.

**Step 2: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: update CLAUDE.md with database setup commands"
```
