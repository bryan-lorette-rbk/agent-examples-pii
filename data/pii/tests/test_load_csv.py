import csv
import io
from pathlib import Path

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from data.pii.model import Base, Person
from data.pii.load_csv import load_csv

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
