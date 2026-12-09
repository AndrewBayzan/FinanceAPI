def test_login_page_has_login_form(client):
    response = client.get("/login")

    assert response.status_code == 200
    assert "Войти в аккаунт" in response.text
    assert 'data-endpoint="/auth/login"' in response.text
    assert 'href="/register"' in response.text


def test_navbar_does_not_show_features_or_documentation(client):
    response = client.get("/home")

    assert response.status_code == 200
    navbar = response.text.split("</nav>", maxsplit=1)[0]
    assert 'href="/home#features"' not in navbar
    assert 'href="/docs"' not in navbar
    assert 'href="/home"' in navbar


def test_register_page_has_registration_form(client):
    response = client.get("/register")

    assert response.status_code == 200
    assert "Создать аккаунт" in response.text
    assert 'data-endpoint="/users/register"' in response.text
    assert 'name="password_confirm"' in response.text
    assert 'href="/login"' in response.text


def test_auth_script_is_available(client):
    response = client.get("/static/js/auth.js")

    assert response.status_code == 200
    assert "credentials: \"same-origin\"" in response.text


def test_session_script_is_available(client):
    response = client.get("/static/js/session.js")

    assert response.status_code == 200
    assert 'fetch("/users/me"' in response.text


def test_amount_formatter_is_available(client):
    response = client.get("/static/js/amount-format.js")

    assert response.status_code == 200
    assert "data-finance-amount" in response.text
    assert "normalize(value)" in response.text
