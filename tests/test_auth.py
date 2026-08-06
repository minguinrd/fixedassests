def test_login_page_loads(client):
    response = client.get("/login")
    assert response.status_code == 200


def test_login_success(auth_client):
    response = auth_client.get("/dashboard")
    assert response.status_code == 200


def test_login_failure(client):
    response = client.post("/login", data={"username": "wrong", "password": "wrong"})
    assert response.status_code == 200
    assert b"incorrectos" in response.data


def test_logout(auth_client):
    response = auth_client.get("/logout", follow_redirects=True)
    assert response.status_code == 200
