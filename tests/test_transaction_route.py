from decimal import Decimal

from app.enums.transaction import TransactionType

def test_transaction_get(client, test_user, test_account, test_category, test_transaction):
    response = client.get(
        f"/transactions/{test_transaction.id}",
        params={"account_id": test_account.id}
    )

    assert response.status_code == 401

    response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "1111"
        }
    )
    assert response.status_code == 200

    response = client.get(
        f"/transactions/{test_transaction.id}",
        params={"account_id": test_account.id}
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == test_transaction.id
    assert data["account_id"] == test_account.id
    assert data["category_id"] == test_category.id
    assert data["type"] == "income"
    assert data["description"] == "Salary"
    assert Decimal(data["amount"]) == Decimal("10000")
    assert data["created_at"] is not None

def test_transactions_get(client, test_user, test_account, test_category, test_transaction):
    response = client.get("/transactions/", params={"account_id": test_account.id})

    assert response.status_code == 401

    response = client.post(
        "/auth/login",
        json={
            "email": test_user.email,
            "password": "1111"
        }
    )
    assert response.status_code == 200

    response = client.get("/transactions/", params={"account_id": test_account.id})

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1 
    assert data[0]["id"] == test_transaction.id
    assert data[0]["account_id"] == test_account.id
    assert data[0]["category_id"] == test_category.id
    assert data[0]["type"] == "income"
    assert data[0]["description"] == "Salary"
    assert Decimal(data[0]["amount"]) == Decimal("10000")
    assert data[0]["created_at"] is not None

def test_transaction_create(
        client,
        test_user,
        test_account,
        test_category,
        ):
    response = client.post(
        "/transactions/",
        params={"account_id": test_account.id},
        json={
            "category_id":test_category.id,
            "type": TransactionType.INCOME,
            "amount": "10000",
            "description": "Salary"
        }
        )

    assert response.status_code == 401

    response = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "1111"
    })

    assert response.status_code == 200

    response = client.post(
        "/transactions/",
        params={"account_id": test_account.id},
        json={
            "category_id":test_category.id,
            "type": TransactionType.INCOME,
            "amount": "10000",
            "description": "Salary"
        }
    )

    assert response.status_code == 201

def test_transaction_delete(authenticated_client, test_account, test_transaction):
    response = authenticated_client.delete(
        f"/transactions/{test_transaction.id}",
        params={
            "account_id": test_account.id
        }
        )
    assert response.status_code == 204

    response = authenticated_client.get(
        f"/transactions/{test_transaction.id}",
        params={"account_id": test_account.id}
    )
    assert response.status_code == 404


def test_transaction_update(authenticated_client, test_account, test_transaction):
    response = authenticated_client.patch(
        f"/transactions/{test_transaction.id}",
        params={"account_id": test_account.id},
        json={
            "amount": 20000,
            "description": "new_description"
        }
    )
    assert response.status_code == 200
    