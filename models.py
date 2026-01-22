from datetime import datetime
from enum import Enum
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Enum as SqlEnum
from sqlalchemy import Column, Integer, String, ForeignKey, Text, Boolean, DateTime, text
from sqlalchemy.orm import relationship

db = SQLAlchemy()

class ProductCategory(Enum):
    MENSTRUAL_PRODUCTS = "menstrual_products"
    SUPPLEMENTS = "supplements"
    PAIN_RELIEF = "pain_relief"
    WELLNESS = "wellness"

class User(db.Model):
    user_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    date_of_birth = db.Column(db.String(20), nullable=True)
    emergency_contact = db.Column(db.String(15), nullable=True)
    medical_history = db.Column(db.String(500), nullable=True)
    
    # Relationships
    cycles = db.relationship('CycleLog', backref='user', lazy=True)
    budgets = db.relationship('Budget', backref='user', lazy=True)
    purchases = db.relationship('Purchase', backref='user', lazy=True)

class CycleLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    start_date = db.Column(db.Date, nullable=False)
    cycle_length = db.Column(db.Integer, nullable=False)
    period_length = db.Column(db.Integer, nullable=False)
    moods = db.Column(db.String(200), nullable=True)
    symptoms = db.Column(db.String(200), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)

    def __repr__(self):
        return f'<CycleLog {self.id}>'

class Budget(db.Model):
    budget_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    monthly_amount = db.Column(db.Numeric(10, 2), nullable=False)
    currency = db.Column(db.String(3), default='KSH')
    month = db.Column(db.Date, nullable=False)  # First day of target month
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'month', name='unique_user_monthly_budget'),
    )

class Purchase(db.Model):
    purchase_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    product_name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.Enum(ProductCategory), nullable=False)
    cost = db.Column(db.Numeric(10, 2), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    purchase_date = db.Column(db.Date, default=datetime.utcnow)
    is_reusable = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.Index('idx_purchase_date', 'purchase_date'),
        db.Index('idx_category', 'category'),
    )

class Poll(db.Model):
    __tablename__ = 'polls'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('user.user_id'), nullable=False)  # Poll creator
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)  # Poll expiration
    is_active = Column(Boolean, default=True)

    options = relationship("PollOption", back_populates="poll", cascade="all, delete-orphan")
    comments = relationship("PollComment", back_populates="poll", cascade="all, delete-orphan")


class PollOption(db.Model):
    __tablename__ = 'poll_options'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    poll_id = Column(Integer, ForeignKey('polls.id'), nullable=False)
    option_text = Column(String(255), nullable=False)
    votes = Column(Integer, default=0)

    poll = relationship("Poll", back_populates="options")


class PollVote(db.Model):
    __tablename__ = 'poll_votes'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    poll_id = Column(Integer, ForeignKey('polls.id'), nullable=False)
    option_id = Column(Integer, ForeignKey('poll_options.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('user.user_id'), nullable=False)

    poll = relationship("Poll")
    option = relationship("PollOption")


class PollComment(db.Model):
    __tablename__ = 'poll_comments'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    poll_id = Column(Integer, ForeignKey('polls.id'), nullable=False)
    user_id = Column(Integer, ForeignKey('user.user_id'), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    poll = relationship("Poll", back_populates="comments")

def get_monthly_budget_summary(user_id):
    query = text("""
        SELECT 
            b.amount AS total_budget,
            IFNULL(SUM(p.cost * p.quantity), 0) AS total_spent
        FROM budgets b
        LEFT JOIN purchases p 
            ON b.user_id = p.user_id 
            AND strftime('%Y-%m', p.purchase_date) = b.month
        WHERE b.user_id = :user_id 
        AND b.month = strftime('%Y-%m', 'now')
    """)
    result = db.session.execute(query, {'user_id': user_id}).fetchone()
    return result   