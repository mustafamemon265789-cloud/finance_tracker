from services import TransactionService
from database import db
import datetime

service = TransactionService()

# Get the first user (assuming user exists)
with db.get_connection() as conn:
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users LIMIT 1")
    user = cursor.fetchone()

if not user:
    print("No user found! Please register a user first.")
    exit(1)

user_id = user['id']

# Get or Create Business
businesses = service.get_businesses(user_id)
if not businesses:
    print("Creating default business...")
    business_id = service.create_business(user_id, "My Business", "USD")
else:
    business_id = businesses[0]['id']

# Get Categories
categories = service.get_categories()
cat_map = {c['name'].lower(): c['id'] for c in categories}
# {'sales': 1, 'rent': 3, ...}

print(f"Seeding transactions for Business ID: {business_id}")

data = [
    # type, amount, desc, category_name
    ('income', 5000, 'Project Payment', 'consulting'),
    ('income', 1200, 'Affiliate Sales', 'sales'),
    ('expense', 1500, 'Office Rent', 'rent'),
    ('expense', 200, 'Team Lunch', 'food'), # Food might not be in defaults seeded? Let's check debug output: Sales, Consulting, Rent, Salaries, Utilities, Marketing, Office Supplies, Travel. Food is missing!
    ('expense', 300, 'Flight to NY', 'travel'),
    ('expense', 50, 'Paper & Ink', 'office supplies'),
    ('expense', 100, 'Facebook Ads', 'marketing'),
    ('expense', 120, 'Electricity Bill', 'utilities')
]

count = 0
for type, amount, desc, cat_name in data:
    cat_id = cat_map.get(cat_name)
    # If category doesn't exist (like Food), let it be None (Auto-detect test)
    
    service.add_transaction(
        business_id=business_id,
        amount=amount,
        date=datetime.date.today().strftime("%Y-%m-%d"),
        description=desc,
        type=type,
        category_id=cat_id
    )
    print(f"Added {type}: {desc} (${amount})")
    count += 1

print(f"Successfully added {count} transactions.")
