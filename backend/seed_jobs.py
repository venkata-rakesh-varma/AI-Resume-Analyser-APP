
import csv

from sqlalchemy.orm import Session

from app.database.connection import SessionLocal, Base, engine
from app.models.models import Job, Skill


Base.metadata.create_all(bind=engine)


def seed_jobs():

    db: Session = SessionLocal()

    try:
        with open(
            "../datasets/jobs.csv",
            "r",
            encoding="utf-8"
        ) as file:

            reader = csv.DictReader(file)

            for row in reader:

                job = Job(
                    title=row["title"],
                    company=row["company"],
                    description=row["description"],
                    experience_level=row["experience_level"],
                    location=row["location"]
                )

                skill_names = row["skills"].split(";")

                for name in skill_names:

                    name = name.strip()

                    skill = db.query(Skill).filter_by(
                        name=name
                    ).first()

                    if skill is None:
                        skill = Skill(name=name)
                        db.add(skill)
                        db.flush()

                    job.skills.append(skill)

                db.add(job)

            db.commit()

        print("Jobs inserted successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_jobs()
