from dataclasses import dataclass
from typing import Optional
from datetime import datetime

@dataclass
class User:
    id: int
    username: str
    password_hash: str
    created_at: datetime

@dataclass
class Business:
    id: int
    user_id: int
    name: str
    currency: str
    created_at: datetime

@dataclass
class Category:
    id: int
    name: str
    type: str
    is_default: bool

@dataclass
class Transaction:
    id: int
    business_id: int
    category_id: int
    amount: float
    date: str
    description: str
    type: str # 'income' or 'expense'
    created_at: datetime
