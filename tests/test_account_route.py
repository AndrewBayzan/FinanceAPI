from decimal import Decimal
from app.models.users import User
from app.models.accounts import Account
from app.core.security import hash_password


def test_account_create(authenticated_client):
    response = authenticated_client.post(
        "/accounts", 
        json={
            "name": "New_test_account",
            "initial_balance": "1000.00"
        }
        )
    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "New_test_account"
    assert Decimal(data["initial_balance"]) == Decimal("1000.00")

def test_get_accounts(authenticated_client, test_account):
    response = authenticated_client.get("/accounts/")
    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["name"] == "Test_account"
    assert data[0]["currency"] == "RUB"
    assert data[0]["initial_balance"] == "1000.00"

def test_get_account(authenticated_client, test_account):
    response = authenticated_client.get(f"/accounts/{test_account.id}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == test_account.id
    assert data["name"] == "Test_account"
    assert data["currency"] == "RUB"
    assert data["initial_balance"] == "1000.00"


def test_get_account_wrong_user(authenticated_client, db, test_account):
    user2 = User(
        username="testuser2",
        email="test2@example.com",
        password_hash=hash_password("1111")
    )
    db.add(user2)
    db.commit()
    db.refresh(user2)

    account2 = Account(
        user_id=user2.id,
        name="Test_account",
        currency="RUB",
        initial_balance="1000.00"
    )
    db.add(account2)
    db.commit()
    db.refresh(account2)

    response = authenticated_client.post("/auth/login",
    json = {
        "email": "test2@example.com",
        "password": "1111"
    })
    assert response.status_code == 200

    response = authenticated_client.get(f"/accounts/{account2.id}")
    assert response.status_code == 200

    response = authenticated_client.get(f"/accounts/{test_account.id}")

    assert response.status_code == 404
        

def test_get_account_balance(authenticated_client, test_account):
    response = authenticated_client.get("/accounts/balances")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0] is not None
    assert data[0]["id"] == test_account.id
    assert data[0]["name"] == "Test_account"
    assert float(data[0]["initial_balance"]) == 1000.00
    assert float(data[0]["income"]) == 0.00
    assert float(data[0]["expense"]) == 0.00
    assert float(data[0]["balance"]) == 1000.00

def test_account_update_name(authenticated_client, test_account):
    response = authenticated_client.patch(f"/accounts/{test_account.id}",
    json = {
        "name": "Updated_account"
    })

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == test_account.id
    assert data["name"] == "Updated_account"

def test_account_update_initial_balance(authenticated_client, test_account):
    response = authenticated_client.patch(f"/accounts/{test_account.id}",
    json = {
        "initial_balance" : "500.00"
    })

    assert response.status_code == 200

    data = response.json()

    assert data["name"] == "Test_account"
    assert Decimal(data["initial_balance"]) == Decimal("500.00")

def test_account_update_wrong_user(authenticated_client, db, test_account):
    user2 = User(
        username="testuser2",
        email="test2@example.com",
        password_hash=hash_password("1111")
    )
    db.add(user2)
    db.commit()
    db.refresh(user2)
    
    account2 = Account(
        user_id=user2.id,
        name="Test_account",
        currency="RUB",
        initial_balance="1000.00"
    )
    db.add(account2)
    db.commit()
    db.refresh(account2)


    response = authenticated_client.patch(f"/accounts/{account2.id}",
    json = {"name": "Its not my account"}
    )
    
    assert response.status_code == 404 
    db.refresh(account2)

    assert account2.name == "Test_account"


def test_account_delete(authenticated_client, test_account):
    response = authenticated_client.delete(f"/accounts/{test_account.id}")

    assert response.status_code == 204
    assert authenticated_client.get(f"/accounts/{test_account.id}").status_code == 404
