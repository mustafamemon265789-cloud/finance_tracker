import hashlib
import secrets
import datetime
import csv
import io
import math
from typing import List, Dict, Any, Optional
from database import db
from models import User, Transaction

class AuthService:
    def register(self, username, password):
        salt = secrets.token_hex(16)
        password_hash = self._hash_password(password, salt)
        final_hash = f"{salt}:{password_hash}"
        
        try:
            with db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)", (username, final_hash))
                conn.commit()
                return True
        except Exception as e:
            print(f"Error registering user: {e}")
            return False

    def login(self, username, password):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
            user = cursor.fetchone()
            
            if not user:
                return None
            
            stored_salt, stored_hash = user['password_hash'].split(':')
            if self._hash_password(password, stored_salt) == stored_hash:
                session_token = secrets.token_hex(32)
                expires_at = datetime.datetime.now() + datetime.timedelta(days=1)
                cursor.execute("INSERT INTO sessions (session_id, user_id, expires_at) VALUES (?, ?, ?)",
                               (session_token, user['id'], expires_at))
                conn.commit()
                return session_token
        return None

    def get_user_from_session(self, session_token):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT u.id, u.username 
                FROM sessions s
                JOIN users u ON s.user_id = u.id
                WHERE s.session_id = ? AND s.expires_at > ?
            """, (session_token, datetime.datetime.now()))
            row = cursor.fetchone()
            if row:
                return User(id=row['id'], username=row['username'], password_hash="", created_at=None)
        return None
        
    def logout(self, session_token):
        with db.get_connection() as conn:
            conn.execute("DELETE FROM sessions WHERE session_id = ?", (session_token,))
            conn.commit()

    def _hash_password(self, password, salt):
        return hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()

class TransactionService:
    def create_business(self, user_id, name, currency):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("INSERT INTO businesses (user_id, name, currency) VALUES (?, ?, ?)", (user_id, name, currency))
            conn.commit()
            return cursor.lastrowid

    def get_businesses(self, user_id):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM businesses WHERE user_id = ?", (user_id,))
            return [dict(row) for row in cursor.fetchall()]

    def add_transaction(self, business_id, amount, date, description, type, category_id=None):
        # Smart categorization if no category provided
        if not category_id and description:
            category_id = self._predict_category(description)

        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO transactions (business_id, category_id, amount, date, description, type)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (business_id, category_id, amount, date, description, type))
            conn.commit()
            return cursor.lastrowid

    def get_transactions(self, business_id):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT t.*, c.name as category_name 
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.business_id = ?
                ORDER BY t.date DESC
            """, (business_id,))
            return [dict(row) for row in cursor.fetchall()]

    def get_categories(self):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM categories")
            return [dict(row) for row in cursor.fetchall()]

    def _predict_category(self, description):
        description = description.lower()
        # Basic keyword matching
        keywords = {
            'food': 1, 'market': 6, 'uber': 8, 'travel': 8, 'salary': 4,
            'rent': 3, 'power': 5, 'water': 5, 'client': 2
        }
        # In a real app we would query categories to match IDs accurately
        # This is a stub for the "Smart categorization" logic
        for key, cat_id in keywords.items():
            if key in description:
                return cat_id
        return None

class AnalysisService:
    def get_financial_summary(self, business_id):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Current Totals
            cursor.execute("""
                SELECT type, SUM(amount) as total 
                FROM transactions 
                WHERE business_id = ? 
                GROUP BY type
            """, (business_id,))
            rows = cursor.fetchall()
            summary = {'income': 0, 'expense': 0, 'recent_transactions': [], 'top_categories': [], 'last_month_comparison': {}}
            for row in rows:
                summary[row['type']] = row['total']
            
            summary['net_profit'] = summary['income'] - summary['expense']
            summary['savings_rate'] = round((summary['net_profit'] / summary['income'] * 100), 1) if summary['income'] > 0 else 0

            # Recent Transactions (last 5)
            cursor.execute("""
                SELECT t.id, t.amount, t.date, COALESCE(t.description, 'Transaction') as description, t.type, 
                       COALESCE(c.name, 'Uncategorized') as category_name
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.business_id = ?
                ORDER BY t.date DESC, t.id DESC
                LIMIT 5
            """, (business_id,))
            summary['recent_transactions'] = [dict(row) for row in cursor.fetchall()]

            # Top 3 Expense Categories
            cursor.execute("""
                SELECT COALESCE(c.name, 'Other') as name, SUM(t.amount) as total
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.business_id = ? AND t.type = 'expense'
                GROUP BY name
                ORDER BY total DESC
                LIMIT 3
            """, (business_id,))
            summary['top_categories'] = [dict(row) for row in cursor.fetchall()]

            # Simple month-over-month comparison
            # Get current month vs last month
            today = datetime.date.today()
            first_this = today.replace(day=1).strftime("%Y-%m-%d")
            first_last = (today.replace(day=1) - datetime.timedelta(days=1)).replace(day=1).strftime("%Y-%m-%d")
            
            cursor.execute("""
                SELECT 
                    SUM(CASE WHEN date >= ? THEN amount ELSE 0 END) as this_month,
                    SUM(CASE WHEN date >= ? AND date < ? THEN amount ELSE 0 END) as last_month
                FROM transactions 
                WHERE business_id = ? AND type = 'expense'
            """, (first_this, first_last, first_this, business_id))
            comp = cursor.fetchone()
            if comp and comp['last_month'] and comp['last_month'] > 0:
                diff = ((comp['this_month'] - comp['last_month']) / comp['last_month']) * 100
                summary['last_month_comparison']['expense_change'] = round(diff, 1)
            else:
                summary['last_month_comparison']['expense_change'] = 0

            return summary

    def get_expense_breakdown(self, business_id):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COALESCE(c.name, 'Uncategorized') as name, SUM(t.amount) as total
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.business_id = ? AND t.type = 'expense'
                GROUP BY name
                ORDER BY total DESC
            """, (business_id,))
            return [dict(row) for row in cursor.fetchall()]

    def get_cash_flow_forecast(self, business_id, days=30):
        # Simple Linear Regression on daily balance
        txns = self._get_daily_totals(business_id)
        if len(txns) < 2:
            return []

        # Prepare data: x = day index, y = cumulative balance
        dates = sorted(txns.keys())
        x = list(range(len(dates)))
        y = []
        cumulative = 0
        for d in dates:
            cumulative += txns[d]
            y.append(cumulative)

        # Calculate slope (m) and intercept (b)
        n = len(x)
        sum_x = sum(x)
        sum_y = sum(y)
        sum_xy = sum(i*j for i, j in zip(x, y))
        sum_xx = sum(i*i for i in x)
        
        if (n * sum_xx - sum_x * sum_x) == 0:
            return [] # Cannot regress

        m = (n * sum_xy - sum_x * sum_y) / (n * sum_xx - sum_x * sum_x)
        b = (sum_y - m * sum_x) / n

        # Forecast
        forecast = []
        last_date = datetime.datetime.strptime(dates[-1], "%Y-%m-%d")
        for i in range(1, days + 1):
            future_x = x[-1] + i
            future_val = m * future_x + b
            future_date = (last_date + datetime.timedelta(days=i)).strftime("%Y-%m-%d")
            forecast.append({'date': future_date, 'predicted_balance': round(future_val, 2)})
            
        return forecast

    def detect_anomalies(self, business_id):
        # Detect transactions that are statistical outliers (Z-Score > 2.5)
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM transactions WHERE business_id = ?", (business_id,))
            txns = [dict(row) for row in cursor.fetchall()]
        
        if len(txns) < 5:
            return []

        amounts = [t['amount'] for t in txns]
        mean = sum(amounts) / len(amounts)
        variance = sum((x - mean) ** 2 for x in amounts) / len(amounts)
        std_dev = math.sqrt(variance)

        if std_dev == 0:
            return []

        anomalies = []
        for t in txns:
            z_score = (t['amount'] - mean) / std_dev
            if abs(z_score) > 2.5: # 2.5 sigma
                t['z_score'] = round(z_score, 2)
                anomalies.append(t)
        
        return anomalies

    def generate_csv_report(self, business_id):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT t.date, COALESCE(t.description, 'Transaction') as description, 
                       t.amount, t.type, COALESCE(c.name, 'Uncategorized') as category
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE business_id = ?
                ORDER BY t.date
            """, (business_id,))
            rows = cursor.fetchall()
        
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Date', 'Description', 'Amount', 'Type', 'Category'])
        for row in rows:
            writer.writerow([row['date'], row['description'], row['amount'], row['type'], row['category']])
        
        return output.getvalue()

    def _get_daily_totals(self, business_id):
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT date, amount, type FROM transactions WHERE business_id = ?", (business_id,))
            rows = cursor.fetchall()
            
        daily = {}
        for row in rows:
            d = row['date']
            val = row['amount'] if row['type'] == 'income' else -row['amount']
            daily[d] = daily.get(d, 0) + val
        return daily
