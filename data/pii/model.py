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
