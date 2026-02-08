import sqlite3
import datetime
import random
from services import TransactionService, AuthService
from database import db

def seed_data():
    auth = AuthService()
    service = TransactionService()
    
    username = "testuser"
    password = "password123"
    
    # 1. Register user if not exists
    auth.register(username, password)
    
    # 2. Login to get user ID
    with db.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        user_id = user['id']
    
    # 3. Create business
    businesses = service.get_businesses(user_id)
    if not businesses:
        business_id = service.create_business(user_id, "FutureTech Solutions", "USD")
    else:
        business_id = businesses[0]['id']
    
    # 4. Generate Transactions over 10 days
    categories = service.get_categories()
    income_cats = [c['id'] for c in categories if c['type'] == 'income']
    expense_cats = [c['id'] for c in categories if c['type'] == 'expense']
    
    today = datetime.date.today()
    for i in range(15):
        date = (today - datetime.timedelta(days=i)).strftime("%Y-%m-%d")
        
        # Add Income
        if random.random() > 0.6:
            service.add_transaction(
                business_id=business_id,
                amount=random.randint(1000, 3000),
                date=date,
                description=f"Client Payment {i}",
                type='income',
                category_id=random.choice(income_cats)
            )
            
        # Add Expenses
        for _ in range(random.randint(1, 3)):
            service.add_transaction(
                business_id=business_id,
                amount=random.randint(50, 500),
                date=date,
                description=f"Expense Item {i}",
                type='expense',
                category_id=random.choice(expense_cats)
            )
            
    # Add an anomaly
    service.add_transaction(
        business_id=business_id,
        amount=15000,
        date=today.strftime("%Y-%m-%d"),
        description="Massive Server Upgrade",
        type='expense',
        category_id=None # Test auto-detect
    )

    print("Successfully seeded transactions for 'testuser'!")
    print("Login with: testuser / password123")

if __name__ == "__main__":
    seed_data()
