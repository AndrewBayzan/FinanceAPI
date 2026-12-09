from sqlalchemy import text

from app.models.accounts import Account
from app.models.users import User


def test_accounts_page_prompts_to_create_first_account(authenticated_client):
    response = authenticated_client.get("/dashboard/accounts")

    assert response.status_code == 200
    assert "Пока нет счетов" in response.text
    assert 'data-account-form' in response.text
    assert "Создать счёт" in response.text


def test_accounts_page_shows_user_account_and_balance(authenticated_client, test_account):
    response = authenticated_client.get("/dashboard/accounts")

    assert response.status_code == 200
    assert test_account.name in response.text
    assert "1,000.00 RUB" in response.text
    assert f"/dashboard/accounts/{test_account.id}" in response.text


def test_account_page_shows_transactions(
    authenticated_client,
    db,
    test_user,
    test_account,
    test_category,
):
    db.execute(
        text(
            "INSERT INTO transactions "
            "(user_id, account_id, category_id, type, amount, description) "
            "VALUES (:user_id, :account_id, :category_id, :type, :amount, :description)"
        ),
        {
            "user_id": test_user.id,
            "account_id": test_account.id,
            "category_id": test_category.id,
            "type": "income",
            "amount": 10_000,
            "description": "Salary",
        },
    )
    db.commit()

    response = authenticated_client.get(
        f"/dashboard/accounts/{test_account.id}"
    )

    assert response.status_code == 200
    assert test_account.name in response.text
    assert "Транзакции" in response.text
    assert "Salary" in response.text
    assert "+10,000.00 RUB" in response.text


def test_account_page_does_not_expose_another_users_account(
    authenticated_client,
    db,
):
    other_user = User(
        username="otheruser",
        email="other@example.com",
        password_hash="not-used",
    )
    db.add(other_user)
    db.commit()
    db.refresh(other_user)

    account = Account(
        user_id=other_user.id,
        name="Private account",
        initial_balance="500.00",
    )
    db.add(account)
    db.commit()
    db.refresh(account)

    response = authenticated_client.get(
        f"/dashboard/accounts/{account.id}"
    )

    assert response.status_code == 404
    assert "Private account" not in response.text


def test_account_pages_redirect_guests_to_login(client):
    response = client.get("/dashboard/accounts", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/login"
