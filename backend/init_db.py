
from app.database.connection import engine, Base
from app.models.models import Job, Skill, Resume, Resource

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")
