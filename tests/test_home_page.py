def test_home_page_uses_shared_navigation(client):
    for path in ("/", "/home"):
        response = client.get(path)

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/html")
        assert "FinanceAPI" in response.text
        assert 'aria-label="Основная навигация"' in response.text
        assert 'href="/docs"' in response.text


def test_home_page_stylesheet_is_available(client):
    response = client.get("/static/css/site.css")

    assert response.status_code == 200
    assert "--green: #b7f36b" in response.text
