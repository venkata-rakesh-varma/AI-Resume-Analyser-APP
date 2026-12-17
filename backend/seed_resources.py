import csv
import os
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal, Base, engine
from app.models.models import Resource


Base.metadata.create_all(bind=engine)


def seed_resources(csv_path: str | None = None) -> dict[str, int]:
    """Seed learning resources from CSV into PostgreSQL idempotently."""
    if csv_path is None:
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        csv_path = os.path.join(base_dir, "datasets", "resources.csv")

    db: Session = SessionLocal()
    inserted = 0
    skipped = 0

    try:
        with open(csv_path, "r", encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                title = row["title"].strip()
                skill_name = row["skill_name"].strip()
                url = row["url"].strip()
                description = row["description"].strip()

                existing = (
                    db.query(Resource)
                    .filter(
                        Resource.title == title,
                        Resource.skill_name == skill_name,
                    )
                    .first()
                )
                if existing is not None:
                    skipped += 1
                    continue

                resource = Resource(
                    title=title,
                    skill_name=skill_name,
                    url=url,
                    description=description,
                )
                db.add(resource)
                inserted += 1

        db.commit()
        print(f"Resources seeded: {inserted} inserted, {skipped} skipped.")
        return {"inserted": inserted, "skipped": skipped}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_resources()
