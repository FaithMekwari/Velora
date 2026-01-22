from app import app, db  # Import app and database instance
from models import CycleLog  # Import the CycleLog model

# Push an application context to allow database access
with app.app_context():
    db.session.query(CycleLog).delete()  # Delete all cycle log records
    db.session.commit()
    print("Cycle log data cleared successfully!")
