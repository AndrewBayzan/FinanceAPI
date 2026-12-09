def test_refresh_endpoint_rotates_auth_cookies(authenticated_client):
    previous_refresh_token = authenticated_client.cookies.get("refresh_token")

    response = authenticated_client.post("/auth/refresh")

    assert response.status_code == 200
    assert authenticated_client.cookies.get("refresh_token") != previous_refresh_token
    assert authenticated_client.get("/users/me").status_code == 200


def test_accounts_page_refreshes_an_expired_access_token(authenticated_client):
    authenticated_client.cookies.set("access_token", "expired-token")

    response = authenticated_client.get("/dashboard/accounts")

    assert response.status_code == 200
    assert "access_token=" in response.headers.get("set-cookie", "")
    assert authenticated_client.get("/users/me").status_code == 200


def test_current_user_check_refreshes_an_expired_access_token(authenticated_client):
    authenticated_client.cookies.set("access_token", "expired-token")

    response = authenticated_client.get("/users/me")

    assert response.status_code == 200
    assert "access_token=" in response.headers.get("set-cookie", "")
