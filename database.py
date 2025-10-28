"""
Database models and operations for the Subscription Budget Manager.
Handles users, subscriptions, and budget data with SQLite.
"""

import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from typing import Optional, List, Dict, Any


class Database:
    """Database manager for subscription budget tracking."""

    def __init__(self, db_name: str = 'subscriptions.db'):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        """Create a database connection."""
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        """Initialize database tables."""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                monthly_budget REAL DEFAULT 0.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Subscriptions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                cost REAL NOT NULL,
                plan_type TEXT NOT NULL,
                value_rating INTEGER NOT NULL,
                rollover_date INTEGER,
                shared_plan BOOLEAN DEFAULT 0,
                shared_users INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            )
        ''')

        # Create index for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_user_subscriptions
            ON subscriptions(user_id)
        ''')

        conn.commit()
        conn.close()

    # User operations
    def create_user(self, username: str, password: str) -> Optional[int]:
        """Create a new user account."""
        conn = self.get_connection()
        cursor = conn.cursor()

        try:
            password_hash = generate_password_hash(password)
            cursor.execute(
                'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                (username, password_hash)
            )
            conn.commit()
            user_id = cursor.lastrowid
            conn.close()
            return user_id
        except sqlite3.IntegrityError:
            conn.close()
            return None

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()

        if user:
            return dict(user)
        return None

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user by ID."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
        user = cursor.fetchone()
        conn.close()

        if user:
            return dict(user)
        return None

    def verify_password(self, username: str, password: str) -> bool:
        """Verify user password."""
        user = self.get_user(username)
        if user:
            return check_password_hash(user['password_hash'], password)
        return False

    def update_budget(self, user_id: int, budget: float) -> bool:
        """Update user's monthly budget."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE users SET monthly_budget = ? WHERE id = ?',
            (budget, user_id)
        )
        conn.commit()
        success = cursor.rowcount > 0
        conn.close()
        return success

    # Subscription operations
    def add_subscription(self, user_id: int, name: str, cost: float,
                        plan_type: str, value_rating: int, rollover_date: int = 1,
                        shared_plan: bool = False, shared_users: int = 1) -> Optional[int]:
        """Add a new subscription."""
        conn = self.get_connection()
        cursor = conn.cursor()

        # Check for duplicate subscription name
        cursor.execute(
            'SELECT id FROM subscriptions WHERE user_id = ? AND LOWER(name) = LOWER(?)',
            (user_id, name)
        )
        if cursor.fetchone():
            conn.close()
            return None

        cursor.execute('''
            INSERT INTO subscriptions
            (user_id, name, cost, plan_type, value_rating, rollover_date,
             shared_plan, shared_users)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (user_id, name, cost, plan_type, value_rating, rollover_date,
              shared_plan, shared_users))

        conn.commit()
        sub_id = cursor.lastrowid
        conn.close()
        return sub_id

    def get_subscriptions(self, user_id: int) -> List[Dict[str, Any]]:
        """Get all subscriptions for a user."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM subscriptions WHERE user_id = ? ORDER BY name',
            (user_id,)
        )
        subscriptions = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return subscriptions

    def get_subscription(self, sub_id: int, user_id: int) -> Optional[Dict[str, Any]]:
        """Get a specific subscription."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'SELECT * FROM subscriptions WHERE id = ? AND user_id = ?',
            (sub_id, user_id)
        )
        subscription = cursor.fetchone()
        conn.close()

        if subscription:
            return dict(subscription)
        return None

    def update_subscription(self, sub_id: int, user_id: int, **kwargs) -> bool:
        """Update subscription fields."""
        allowed_fields = ['name', 'cost', 'plan_type', 'value_rating',
                         'rollover_date', 'shared_plan', 'shared_users']

        updates = []
        values = []

        for field, value in kwargs.items():
            if field in allowed_fields:
                updates.append(f'{field} = ?')
                values.append(value)

        if not updates:
            return False

        updates.append('updated_at = CURRENT_TIMESTAMP')
        values.extend([sub_id, user_id])

        conn = self.get_connection()
        cursor = conn.cursor()
        query = f'UPDATE subscriptions SET {", ".join(updates)} WHERE id = ? AND user_id = ?'
        cursor.execute(query, values)
        conn.commit()
        success = cursor.rowcount > 0
        conn.close()
        return success

    def delete_subscription(self, sub_id: int, user_id: int) -> bool:
        """Delete a subscription."""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'DELETE FROM subscriptions WHERE id = ? AND user_id = ?',
            (sub_id, user_id)
        )
        conn.commit()
        success = cursor.rowcount > 0
        conn.close()
        return success

    def get_total_monthly_cost(self, user_id: int) -> float:
        """Calculate total monthly cost of all subscriptions."""
        subscriptions = self.get_subscriptions(user_id)
        total = 0.0

        for sub in subscriptions:
            monthly_cost = sub['cost']
            if sub['plan_type'] == 'annual':
                monthly_cost = sub['cost'] / 12

            # Adjust for shared plans
            if sub['shared_plan'] and sub['shared_users'] > 1:
                monthly_cost = monthly_cost / sub['shared_users']

            total += monthly_cost

        return round(total, 2)
