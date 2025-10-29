"""
Main Flask application for Subscription Budget Manager.
Handles routing, authentication, and API endpoints.
"""

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from functools import wraps
import os

from database import Database
from recommendation import SubscriptionRecommender


app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access this page.'

# Initialize database
db = Database()


class User(UserMixin):
    """User class for Flask-Login."""

    def __init__(self, user_id, username, monthly_budget):
        self.id = user_id
        self.username = username
        self.monthly_budget = monthly_budget


@login_manager.user_loader
def load_user(user_id):
    """Load user for Flask-Login."""
    user_data = db.get_user_by_id(int(user_id))
    if user_data:
        return User(user_data['id'], user_data['username'], user_data['monthly_budget'])
    return None


# Routes
@app.route('/')
def index():
    """Home page - redirect to login or dashboard."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    """User registration page."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        u = request.form.get('username', '').strip()
        p = request.form.get('password', '')
        cp = request.form.get('confirm_password', '')

        # Declarative validators: each is (predicate, message)
        validators = [
            (lambda u,p,cp: bool(u and p), 'Username and password are required.'),
            (lambda u,p,cp: len(u) >= 3, 'Username must be at least 3 characters long.'),
            (lambda u,p,cp: len(p) >= 6, 'Password must be at least 6 characters long.'),
            (lambda u,p,cp: p == cp, 'Passwords do not match.'),
        ]

        errors = [msg for pred, msg in validators if not pred(u, p, cp)]

        if not errors and db.get_user(u):
            errors.append('Username already exists.')

        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('register.html')

        if db.create_user(u, p) is None:
            flash('Unable to create account. Try a different username.', 'error')
            return render_template('register.html')

        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login page."""
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Username and password are required.', 'error')
            return render_template('login.html')

        if db.verify_password(username, password):
            user_data = db.get_user(username)
            user = User(user_data['id'], user_data['username'], user_data['monthly_budget'])
            login_user(user)
            flash(f'Welcome back, {username}!', 'success')

            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')
            return render_template('login.html')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """Log out the current user."""
    logout_user()
    flash('You have been logged out.', 'success')
    return redirect(url_for('login'))


@app.route('/dashboard')
@login_required
def dashboard():
    """Main dashboard showing subscriptions and recommendations."""
    subscriptions = db.get_subscriptions(current_user.id)
    budget = current_user.monthly_budget

    # Generate recommendations
    recommendations = SubscriptionRecommender.generate_recommendations(subscriptions, budget)
    annual_savings = SubscriptionRecommender.suggest_annual_savings(subscriptions)

    return render_template('dashboard.html',
                         recommendations=recommendations,
                         annual_savings=annual_savings,
                         budget=budget)


@app.route('/subscriptions')
@login_required
def subscriptions():
    """Page to view and manage all subscriptions."""
    subs = db.get_subscriptions(current_user.id)
    ranked_subs = SubscriptionRecommender.rank_subscriptions(subs)

    return render_template('subscriptions.html', subscriptions=ranked_subs)


@app.route('/subscription/add', methods=['GET', 'POST'])
@login_required
def add_subscription():
    """Add a new subscription."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        cost = request.form.get('cost', '')
        plan_type = request.form.get('plan_type', 'monthly')
        value_rating = request.form.get('value_rating', '')
        rollover_date = request.form.get('rollover_date', '1')
        shared_plan = request.form.get('shared_plan') == 'on'
        shared_users = request.form.get('shared_users', '1')

        # Validation
        errors = []

        if not name:
            errors.append('Subscription name is required.')

        try:
            cost = float(cost)
            if cost <= 0:
                errors.append('Cost must be greater than 0.')
        except (ValueError, TypeError):
            errors.append('Invalid cost value.')

        try:
            value_rating = int(value_rating)
            if not 1 <= value_rating <= 10:
                errors.append('Value rating must be between 1 and 10.')
        except (ValueError, TypeError):
            errors.append('Invalid value rating.')

        try:
            rollover_date = int(rollover_date)
            if not 1 <= rollover_date <= 31:
                errors.append('Rollover date must be between 1 and 31.')
        except (ValueError, TypeError):
            errors.append('Invalid rollover date.')

        try:
            shared_users = int(shared_users)
            if shared_users < 1:
                errors.append('Number of shared users must be at least 1.')
        except (ValueError, TypeError):
            errors.append('Invalid number of shared users.')

        if plan_type not in ['monthly', 'annual']:
            errors.append('Invalid plan type.')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('add_subscription.html')

        # Add subscription
        sub_id = db.add_subscription(
            current_user.id, name, cost, plan_type, value_rating,
            rollover_date, shared_plan, shared_users
        )

        if sub_id:
            flash(f'Subscription "{name}" added successfully!', 'success')
            return redirect(url_for('subscriptions'))
        else:
            flash(f'A subscription named "{name}" already exists.', 'error')
            return render_template('add_subscription.html')

    return render_template('add_subscription.html')


@app.route('/subscription/edit/<int:sub_id>', methods=['GET', 'POST'])
@login_required
def edit_subscription(sub_id):
    """Edit an existing subscription."""
    subscription = db.get_subscription(sub_id, current_user.id)

    if not subscription:
        flash('Subscription not found.', 'error')
        return redirect(url_for('subscriptions'))

    if request.method == 'POST':
        updates = {}

        name = request.form.get('name', '').strip()
        if name:
            updates['name'] = name

        cost = request.form.get('cost', '')
        try:
            cost = float(cost)
            if cost > 0:
                updates['cost'] = cost
        except (ValueError, TypeError):
            pass

        plan_type = request.form.get('plan_type', '')
        if plan_type in ['monthly', 'annual']:
            updates['plan_type'] = plan_type

        value_rating = request.form.get('value_rating', '')
        try:
            value_rating = int(value_rating)
            if 1 <= value_rating <= 10:
                updates['value_rating'] = value_rating
        except (ValueError, TypeError):
            pass

        rollover_date = request.form.get('rollover_date', '')
        try:
            rollover_date = int(rollover_date)
            if 1 <= rollover_date <= 31:
                updates['rollover_date'] = rollover_date
        except (ValueError, TypeError):
            pass

        shared_plan = request.form.get('shared_plan') == 'on'
        updates['shared_plan'] = shared_plan

        shared_users = request.form.get('shared_users', '')
        try:
            shared_users = int(shared_users)
            if shared_users >= 1:
                updates['shared_users'] = shared_users
        except (ValueError, TypeError):
            pass

        if updates and db.update_subscription(sub_id, current_user.id, **updates):
            flash('Subscription updated successfully!', 'success')
            return redirect(url_for('subscriptions'))
        else:
            flash('Failed to update subscription.', 'error')

    return render_template('edit_subscription.html', subscription=subscription)


@app.route('/subscription/delete/<int:sub_id>', methods=['POST'])
@login_required
def delete_subscription(sub_id):
    """Delete a subscription."""
    subscription = db.get_subscription(sub_id, current_user.id)

    if not subscription:
        flash('Subscription not found.', 'error')
        return redirect(url_for('subscriptions'))

    if db.delete_subscription(sub_id, current_user.id):
        flash(f'Subscription "{subscription["name"]}" deleted successfully!', 'success')
    else:
        flash('Failed to delete subscription.', 'error')

    return redirect(url_for('subscriptions'))


@app.route('/subscription/duplicate/<int:sub_id>', methods=['POST'])
@login_required
def duplicate_subscription(sub_id):
    """Duplicate an existing subscription for the current user.

    Creates a copy with a unique name (appends (copy), (copy 2), ... when needed).
    """
    subscription = db.get_subscription(sub_id, current_user.id)
    if not subscription:
        flash('Subscription not found.', 'error')
        return redirect(url_for('subscriptions'))

    orig_name = subscription['name']

    # Collect existing names (lowercased) to pick a unique copy name
    existing = {s['name'].lower() for s in db.get_subscriptions(current_user.id)}

    def unique_name(base):
        if base.lower() not in existing:
            return base
        i = 1
        while True:
            candidate = f"{base} (copy)" if i == 1 else f"{base} (copy {i})"
            if candidate.lower() not in existing:
                return candidate
            i += 1

    new_name = unique_name(orig_name)

    sub_id_new = db.add_subscription(
        current_user.id,
        new_name,
        subscription['cost'],
        subscription['plan_type'],
        subscription['value_rating'],
        subscription.get('rollover_date', 1),
        bool(subscription.get('shared_plan', False)),
        subscription.get('shared_users', 1)
    )

    if sub_id_new:
        flash(f'Subscription "{new_name}" duplicated successfully!', 'success')
    else:
        # This should be rare because we generated a unique name, but handle gracefully.
        flash('Failed to duplicate subscription. Please try again.', 'error')

    return redirect(url_for('subscriptions'))


@app.route('/budget', methods=['GET', 'POST'])
@login_required
def budget():
    """Manage monthly budget."""
    if request.method == 'POST':
        new_budget = request.form.get('budget', '')

        try:
            new_budget = float(new_budget)
            if new_budget < 0:
                flash('Budget cannot be negative.', 'error')
                return render_template('budget.html', current_budget=current_user.monthly_budget)

            if db.update_budget(current_user.id, new_budget):
                current_user.monthly_budget = new_budget
                flash('Budget updated successfully!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Failed to update budget.', 'error')
        except (ValueError, TypeError):
            flash('Invalid budget value.', 'error')

    return render_template('budget.html', current_budget=current_user.monthly_budget)


# Error handlers
@app.errorhandler(404)
def not_found(error):
    """404 error handler."""
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """500 error handler."""
    return render_template('500.html'), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
