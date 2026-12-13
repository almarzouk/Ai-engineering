from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

class Base(DeclarativeBase):
    pass

class Record(Base):
    __tablename__ = "records"
    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str]

if __name__ == "__main__":
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    count = select(func.count()).select_from(Record)
    with Session(engine) as staging:
        candidate = Record(label="Uncommitted")
        staging.add(candidate)
        staging.flush()
        assert candidate.id is not None
        staging.rollback()
    with Session(engine) as reader:
        empty = reader.scalar(count)
    with Session(engine) as editor, editor.begin():
        editor.add(Record(label="Saved"))
    with Session(engine) as reader:
        print(empty, reader.scalar(count))
    engine.dispose()
