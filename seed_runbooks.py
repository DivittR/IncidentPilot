from app.database import SessionLocal, create_tables
from app.services.runbook_service import ingest_runbooks


def main():
    create_tables()

    db = SessionLocal()

    try:
        total_chunks = ingest_runbooks(db)

        print("Runbooks processed successfully!")
        print(f"Total chunks embedded and stored: {total_chunks}")

    except Exception as error:
        print("Runbook ingestion failed:")
        print(error)
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()