from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker
from app.core.config import settings

def _build_engine():
    db_url = settings.DATABASE_URL

    # SQLite - local dev fallback
    if db_url.startswith("sqlite"):
        return create_engine(
            db_url,
            connect_args={"check_same_thread": False},
            pool_pre_ping=True,
        )

    # PostgreSQL / Supabase - use connection pooler parameters
    # Supabase Transaction Pooler (port 6543) doesn't support prepared statements
    connect_args = {"connect_timeout": 10}
    engine_kwargs = {
        "pool_pre_ping": True,
        "pool_size": 5,
        "max_overflow": 10,
        "pool_timeout": 30,
        "pool_recycle": 1800,   # Recycle connections every 30 min (Supabase idle timeout)
    }

    if "supabase" in db_url or "pooler.supabase.com" in db_url:
        # Disable server-side prepared statements for pgBouncer transaction mode
        connect_args["options"] = "-c statement_timeout=30000"
        # psycopg2 parameter: disable prepared statements for transaction pooler
        connect_args["application_name"] = "loanverify_rag"

    return create_engine(
        db_url,
        connect_args=connect_args,
        **engine_kwargs,
    )


engine = _build_engine()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection() -> dict:
    """Health-check helper - returns connection status."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        dialect = engine.dialect.name
        return {"status": "UP", "dialect": dialect, "url_prefix": settings.DATABASE_URL[:30] + "..."}
    except Exception as e:
        return {"status": "DOWN", "error": str(e)}
