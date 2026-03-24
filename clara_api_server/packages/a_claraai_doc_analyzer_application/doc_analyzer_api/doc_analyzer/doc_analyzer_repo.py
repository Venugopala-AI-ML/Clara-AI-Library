from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
# from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import declarative_base



Base = declarative_base()

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, 
    connect_args={"check_same_thread": False},
    )
SessionLocal = sessionmaker(
    autocommit =False,
    autoflush=False, 
    bind=engine,
    future=True
    )


def drop_all_tables(
        db:sessionmaker=SessionLocal
):
    Base.metadata.drop_all(bind=engine)
    return "All tables dropped."


def drop_specific_tables(table_name: str):
    with engine.connect() as conn:
        conn.execute(text(f"DROP TABLE IF EXISTS {table_name};"))
        conn.commit()
    return "Specific tables dropped."


# print(drop_all_tables())
#     # You can also add code here to delete any remaining data in the database if needed






