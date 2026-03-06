from sqlalchemy import create_engine, inspect
from data.pii.model import Base, Person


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
