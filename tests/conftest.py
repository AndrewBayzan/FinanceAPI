from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.dependencies.database import get_db

from app.core.config import settings
from app.db.base import Base
from app import models
from app.core.security import hash_password
from app.enums.transaction import TransactionType
from app.models.accounts import Account
from app.models.categories import Category
from app.models.transactions import Transaction
from app.models.users import User


test_engine = create_engine(settings.test_db_url)

TestSessionLocal = sessionmaker(
    bind=test_engine,
    expire_on_commit=False
)

@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db, None)

@pytest.fixture(scope="session", autouse=True)
def create_test_tables():
    Base.metadata.create_all(test_engine)

@pytest.fixture
def db(create_test_tables):
    connection = test_engine.connect()
    transaction = connection.begin()

    db = TestSessionLocal(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        yield db
    finally:
        db.close()
        transaction.rollback()
        connection.close()

@pytest.fixture
def test_user(db):
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=hash_password("1111")
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    return user


@pytest.fixture
def test_account(db, test_user):
    account = Account(
        user_id=test_user.id,
        name="Test_account",
        currency="RUB",
        initial_balance="1000.00"
    )
    db.add(account)
    db.commit()
    db.refresh(account)

    return account


@pytest.fixture
def test_category(db):
    category = Category(
        name="Salary",
        user_id=None,
        type=TransactionType.INCOME
    )
    db.add(category)
    db.commit()
    db.refresh(category)

    return category


@pytest.fixture
def test_transaction(db, test_user, test_account, test_category):
    transaction = Transaction(
        user_id=test_user.id,
        account_id=test_account.id,
        category_id=test_category.id,
        type=TransactionType.INCOME,
        amount=10_000,
        description="Salary"
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    return transaction


@pytest.fixture
def authenticated_client(client, test_user):
    response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "1111"
        }
    )
    assert response.status_code == 200

    return client