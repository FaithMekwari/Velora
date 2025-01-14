from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    date_of_birth = db.Column(db.String(20), nullable=True)
    emergency_contact = db.Column(db.String(15), nullable=True)
    medical_history = db.Column(db.String(500), nullable=True)

class MenstrualLog(db.Model):
    log_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    start_date = db.Column(db.String(10), nullable=False)
    cycle_length = db.Column(db.Integer, nullable=False)
    symptoms = db.Column(db.String(200), nullable=True)
    notes = db.Column(db.String(500), nullable=True)

class HealthGoals(db.Model):
    goal_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    goal_type = db.Column(db.String(50), nullable=False)
    goal_description = db.Column(db.String(200), nullable=False)
    start_date = db.Column(db.String(10), nullable=False)
    target_date = db.Column(db.String(10), nullable=True)
    progress = db.Column(db.String(100), nullable=True)

# Add other tables following the same pattern (Budget, Financial_Transactions, etc.)

