from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, Blueprint, session
from models import db, User, CycleLog, Purchase, Budget, ProductCategory, Poll, PollOption, PollVote, PollComment, get_monthly_budget_summary
from datetime import datetime, timedelta
from flask_migrate import Migrate
from enum import Enum
from sqlalchemy import and_, or_, text
import secrets, random
from flask_mail import Mail, Message
from werkzeug.security import check_password_hash, generate_password_hash
from flask_cors import CORS

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///velora.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your_secure_secret_key_here'

CORS(app)
db.init_app(app)
migrate = Migrate(app, db)

FEMININE_COLORS = {
    "primary": "#FFB6C1",
    "secondary": "#FF69B4",
    "accent": "#FF1493",
    "background": "#FFF0F5",
    "text": "#4A4A4A"
}

@app.route('/users')
def get_users():
    users = User.query.all()
    return render_template('users.html', users=users)



def calculate_cycle_days(start_date, cycle_length, period_length):
    start = datetime.strptime(start_date, '%Y-%m-%d')
    next_cycle_start = start + timedelta(days=cycle_length)
    ovulation_date = next_cycle_start - timedelta(days=14)
    fertile_start = ovulation_date - timedelta(days=5)
    fertile_end = ovulation_date + timedelta(days=1)

    menstruation_days = [start + timedelta(days=i) for i in range(period_length)]
    fertile_days = [fertile_start + timedelta(days=i) for i in range(7)]
    ovulation_day = [ovulation_date]

    all_days = [start + timedelta(days=i) for i in range(cycle_length)]
    safe_days = [
        day for day in all_days 
        if day not in menstruation_days and not (fertile_start <= day <= fertile_end)
    ]

    # **Determine Current Phase**
    today = datetime.today().date()
    if today in [d.date() for d in menstruation_days]:
        current_phase = "Menstruation"
    elif today in [d.date() for d in fertile_days]:
        current_phase = "Fertile Window"
    elif today in [d.date() for d in ovulation_day]:
        current_phase = "Ovulation"
    else:
        current_phase = "Safe Days"

    return {
        'menstruation': [d.strftime('%Y-%m-%d') for d in menstruation_days],
        'ovulation': [d.strftime('%Y-%m-%d') for d in ovulation_day],
        'fertile': [d.strftime('%Y-%m-%d') for d in fertile_days],
        'safe': [d.strftime('%Y-%m-%d') for d in safe_days],
        'summary': {
            'current_phase': current_phase,
            'cycle_day': (today - start.date()).days + 1,
            'next_period_start': next_cycle_start.strftime('%Y-%m-%d'),
            'avg_cycle_length': cycle_length
        }
    }


app.config['MAIL_SERVER'] = 'smtp.example.com'  # Use your email provider
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'your-email@example.com'
app.config['MAIL_PASSWORD'] = 'your-email-password'

mail = Mail(app)

@app.route("/reset-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email")
        user = User.query.filter_by(email=email).first()

        if user:
            # Generate a reset token (random string)
            reset_token = secrets.token_hex(16)
            user.reset_token = reset_token  # Store token in the database
            db.session.commit()

            # Send the reset link to the user's email
            reset_link = url_for("reset_password", token=reset_token, _external=True)
            msg = Message("Password Reset Request",
                          sender="your-email@example.com",
                          recipients=[email])
            msg.body = f"Click the link to reset your password: {reset_link}"
            mail.send(msg)

            flash("Check your email for the password reset link.", "success")
        else:
            flash("Email not found!", "danger")

    return render_template("reset_password.html")

@app.route('/')
def welcome():
    return render_template('welcome.html', colors=FEMININE_COLORS)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name')  # 🔥 Fetch name properly
        email = request.form.get('email')
        password = request.form.get('password')
        gender = request.form.get('gender')
        date_of_birth = request.form.get('date_of_birth')
        emergency_contact = request.form.get('emergency_contact')
        medical_history = request.form.get('medical_history')

        # Check if any required field is missing
        if not name or not email or not password:
            flash('Please fill in all required fields.', 'danger')
            return redirect(url_for('signup'))

        # Hash the password before storing
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        # Create new user
        new_user = User(
            name=name,
            email=email,
            password=hashed_password,
            gender=gender,
            date_of_birth=date_of_birth,
            emergency_contact=emergency_contact,
            medical_history=medical_history
        )

        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Account created successfully! Please log in.', 'success')
            return redirect(url_for('login'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating account: {str(e)}', 'danger')

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        # Fetch user from database
        user = User.query.filter_by(email=email).first()

        if not user:
            flash('User not found. Please register first.', 'danger')
            return redirect(url_for('signup'))

        # Debugging prints
        print(f"Stored password hash: {user.password}")  
        print(f"Entered password: {password}")  

        # Check hashed password
        if not check_password_hash(user.password, password):
            flash('Incorrect password. Try again.', 'danger')
            return redirect(url_for('login'))

        # Store user session
        session['user_id'] = user.user_id
        session['user_name'] = user.name  

        flash('Login successful!', 'success')
        return redirect(url_for('dashboard'))  

    return render_template('login.html', colors=FEMININE_COLORS)

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html', colors=FEMININE_COLORS)

@app.route('/cycle_log', methods=['GET', 'POST'])
def log_cycle():
    if request.method == 'GET':
        return render_template('cycle_log.html')

    # Get user_id from session
    user_id = session.get('user_id')
    if not user_id:
        flash('User not logged in!', 'warning')
        return redirect(url_for('login'))

    # Debugging: Print user_id to confirm it's set
    print(f"Logging cycle for user_id: {user_id}")

    # Handle form submission
    try:
        start_date = datetime.strptime(request.form['start_date'], '%Y-%m-%d').date()
        cycle_length = request.form['cycle_length']
        period_length = request.form['period_length']
        moods = request.form['moods']
        symptoms = request.form['symptoms']

        new_log = CycleLog(
            user_id=user_id,
            start_date=start_date,
            cycle_length=cycle_length,
            period_length=period_length,
            moods=moods,
            symptoms=symptoms
        )

        db.session.add(new_log)
        db.session.commit()
        flash('Cycle logged successfully!', 'success')
        return redirect(url_for('calendar_view'))

    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Cycle log error: {str(e)}")
        flash('Error saving cycle log. Please try again.', 'danger')

    return render_template('cycle_log.html')


@app.route('/api/cycle-dates', methods=['GET'])
def get_cycle_dates():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({"error": "User not logged in"}), 401

    year = request.args.get('year', type=int)
    month = request.args.get('month', type=int)

    cycle_logs = CycleLog.query.filter_by(user_id=user_id).all()

    if not cycle_logs:
        return jsonify({"error": "No cycle logs found"}), 404

    cycle_data = []
    for log in cycle_logs:
        cycle_days = calculate_cycle_days(log.start_date.strftime('%Y-%m-%d'), log.cycle_length, log.period_length)
        cycle_data.append(cycle_days)

    # Debugging Step: Log the data
    print("Cycle Data Sent to Frontend:", cycle_data)

    return jsonify(cycle_data)



@app.route('/calendar')
def calendar_view():
    return render_template('calendar.html', colors=FEMININE_COLORS)




def determine_phase(last_period_start, next_period_start, avg_cycle_length):
    """
    Determines the current phase of the menstrual cycle.
    """
    if not last_period_start or not next_period_start:
        return "Unknown Phase ❓"

    today = datetime.today().date()
    cycle_day = (today - last_period_start).days  # ✅ Remove .date()

    if cycle_day <= 5:  # Menstruation usually lasts up to 5 days
        return "Menstruation Phase 🌸"
    elif 6 <= cycle_day < (avg_cycle_length - 14):  # Follicular phase
        return "Follicular Phase 🌱"
    elif cycle_day == (avg_cycle_length - 14):  # Exact ovulation day
        return "Ovulation Day 🔥"
    elif (avg_cycle_length - 14) < cycle_day < avg_cycle_length - 5:  # Luteal phase
        return "Luteal Phase 🌕"
    elif (avg_cycle_length - 5) <= cycle_day < avg_cycle_length:  # Pre-menstrual phase
        return "Pre-Menstrual Phase ⚡"
    else:
        return "Waiting for Next Period ⏳"

def calculate_cycle_day(last_period_start):
    """
    Calculates which cycle day the user is currently on.
    """
    if not last_period_start:
        return "Unknown"

    today = datetime.today().date()
    if last_period_start > today:
        return "Upcoming Period"
    
    cycle_day = (today - last_period_start).days + 1  # ✅ Remove .date(), +1 to start from day 1
    return max(1, cycle_day)  # Ensure it's never less than 1

@app.route('/api/budget/set', methods=['POST'])
def set_budget():
    try:
        data = request.get_json()

        # Retrieve data from the request payload
        user_id = data.get('user_id')
        amount = data.get('amount')
        currency = data.get('currency', 'USD')
        month = data.get('month')

        # Check if essential fields are present
        if not user_id or not amount or not month:
            return jsonify({"error": "Missing required fields"}), 400

        # Try to parse the month date string, return error if invalid
        try:
            month = datetime.strptime(month, '%Y-%m-%d').date()
        except ValueError:
            return jsonify({"error": "Invalid date format for 'month'. Expected format: YYYY-MM-DD"}), 400

        # Check if budget already exists for the given month and user
        existing_budget = Budget.query.filter_by(user_id=user_id, month=month).first()

        if existing_budget:
            # Update the existing budget
            existing_budget.monthly_amount = amount
            existing_budget.currency = currency
        else:
            # Create a new budget entry
            new_budget = Budget(
                user_id=user_id,
                monthly_amount=amount,
                currency=currency,
                month=month
            )
            db.session.add(new_budget)

        db.session.commit()

        return jsonify({
            "status": "Budget updated" if existing_budget else "Budget set successfully",
            "new_budget": amount,
            "currency": currency,
            "month": month.strftime('%Y-%m-%d')
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


# In app.py's add_purchase route
@app.route('/api/purchase/add', methods=['POST'])
def add_purchase():
    try:
        data = request.get_json()
        current_user_id = 1  # Replace with real user ID

        # Convert category to lowercase and validate
        category = data['category'].lower()
        if category not in [cat.value for cat in ProductCategory]:
            raise ValueError(f"Invalid category: {category}")

        # Handle date parsing
        if data.get('purchase_date'):
            purchase_date = datetime.strptime(data['purchase_date'], "%Y-%m-%d").date()
        else:
            purchase_date = datetime.utcnow().date()

        # Get the budget for the current user and month
        budget_record = Budget.query.filter_by(user_id=1, month=purchase_date.month, year=purchase_date.year).first()

        if not budget_record:
            raise ValueError("Budget for this month not set.")
        
        remaining_budget = budget_record.amount - budget_record.spent

        # Ensure the purchase cost doesn't exceed the remaining budget
        if float(data['cost']) > remaining_budget:
            raise ValueError("Purchase exceeds available budget.")

        # Handle the new purchase
        new_purchase = Purchase(
            user_id=current_user_id,
            product_name=data['product_name'],
            category=ProductCategory(category),  # Convert string to Enum correctly
            cost=float(data['cost']),
            quantity=int(data.get('quantity', 1)),
            purchase_date=purchase_date
        )

        # Add purchase to the database
        db.session.add(new_purchase)

        # Update the budget record with the new spent amount
        budget_record.spent += float(data['cost'])
        db.session.commit()

        # Return purchase details and updated budget
        return jsonify({
            "status": "Purchase recorded",
            "purchase": {
                "product_name": new_purchase.product_name,
                "category": category,  # Return the correct case
                "cost": float(new_purchase.cost),
                "quantity": new_purchase.quantity,
                "date": purchase_date.isoformat()
            },
            "updated_budget": {
                "monthly_budget": budget_record.amount,
                "spent": budget_record.spent,
                "remaining": budget_record.amount - budget_record.spent
            }
        }), 200

    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400



    
@app.route('/api/purchases', methods=['GET'])
def get_purchases():
    try:
        # Replace with your actual user session handling
        current_user_id = 1  # Temporary for testing
        
        purchases = Purchase.query.filter_by(user_id=current_user_id)\
                      .order_by(Purchase.purchase_date.desc())\
                      .limit(5)\
                      .all()
        
        return jsonify({
            "purchases": [
                {
                    "id": p.purchase_id,
                    "product_name": p.product_name,
                    "category": p.category.value,
                    "cost": float(p.cost),
                    "quantity": p.quantity,
                    "date": p.purchase_date.isoformat()
                } for p in purchases
            ]
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 400
        
@app.route('/budget')
def budget_tracker():
    return render_template('budget_tracker.html')

polls_bp = Blueprint('polls', __name__)

# Create a new poll
@app.route('/polls/create', methods=['POST'])
def create_poll():
    try:
        data = request.get_json()
        title = data.get('title')
        description = data.get('description')
        options = data.get('options')

        if not title or len(options) < 2:
            return jsonify({"error": "Poll must have a title and at least two options"}), 400

        # Save poll to the database (make sure to handle it according to your models)
        poll = Poll(title=title, description=description)
        db.session.add(poll)
        db.session.commit()

        # Save options (ensure options model is set up to reference the Poll)
        for option_text in options:
            option = PollOption(text=option_text, poll_id=poll.id)
            db.session.add(option)
        db.session.commit()

        return jsonify({"message": "Poll created successfully!"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# Get all polls
@polls_bp.route('/polls', methods=['GET'])
def get_polls():
    polls = Poll.query.order_by(Poll.created_at.desc()).all()
    poll_list = [{
        'id': poll.id,
        'title': poll.title,
        'description': poll.description,
        'created_at': poll.created_at,
        'expires_at': poll.expires_at,
        'is_active': poll.is_active,
        'options': [{'id': opt.id, 'text': opt.option_text, 'votes': opt.votes} for opt in poll.options]
    } for poll in polls]
    return jsonify({'polls': poll_list})

# Vote on a poll
@polls_bp.route('/polls/vote', methods=['POST'])
def vote_poll():
    data = request.json
    poll_vote = PollVote(
        poll_id=data['poll_id'],
        option_id=data['option_id'],
        user_id=data['user_id']
    )
    option = PollOption.query.get(data['option_id'])
    option.votes += 1

    db.session.add(poll_vote)
    db.session.commit()
    return jsonify({'message': 'Vote recorded'})

# Comment on a poll
@polls_bp.route('/polls/comment', methods=['POST'])
def comment_poll():
    data = request.json
    comment = PollComment(
        poll_id=data['poll_id'],
        user_id=data['user_id'],
        content=data['content']
    )
    db.session.add(comment)
    db.session.commit()
    return jsonify({'message': 'Comment added'})

@app.route('/polls')
def polls_home():
    return render_template('polls.html')

app.register_blueprint(polls_bp, url_prefix='/polls')





feminine_quotes = [
    "You are more powerful than you know.",
    "Own your story and love yourself through it.",
    "She remembered who she was and the game changed.",
    "Self-care is not a luxury—its a necessity.",
    "A woman is unstoppable after she realizes she deserves better.",
    "You are allowed to rest. You are allowed to grow. You are allowed to shine.",
    "Your vibe attracts your tribe. Stay true to you.",
    "Empowered women empower women.",
]

# API route to get a random quote
@app.route('/api/quote', methods=['GET'])
def get_quote():
    quote = random.choice(feminine_quotes)  # Randomly pick a quote
    return jsonify({"quote": quote})  # Return it as a JSON response

@app.route('/budget_tracking')
def budget_tracking():
    return render_template('budget_tracker.html')  # Replace with actual logic if needed

@app.route('/logout')
def logout():
    #session.clear()  # Clear session data (if using session)
    return redirect(url_for('welcome'))  # Redirect to the welcome page

@app.route('/update_profile', methods=['POST'])
def update_profile():
    # Handle profile update logic here
    return redirect(url_for('settings_page'))

@app.route('/change_password', methods=['POST'])
def change_password():
    # Handle password change logic here
    return redirect(url_for('settings_page'))

@app.route('/update_notifications', methods=['POST'])
def update_notifications():
    # Handle notification preferences logic here
    return redirect(url_for('settings_page'))

@app.route('/settings')
def settings_page():
    return render_template('settings.html')

@app.route('/api/user', methods=['GET'])
def get_user_info():
    # Fetch the first user for demonstration purposes
    user = 1()  # Replace with session-based or specific user logic
    if user:
        user_data = {
            "username": user.username,
            "email": user.email,
            "last_login": user.last_login.strftime('%Y-%m-%d %H:%M:%S') if user.last_login else "Never",
        }
        return jsonify(user_data)  # Return user data as JSON
    else:
        return jsonify({"error": "User not found"}), 404


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)