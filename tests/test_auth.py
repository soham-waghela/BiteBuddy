from sqlalchemy import select

from app.models import User
from tests.helpers import create_post, login, register, register_and_login


async def test_register_success(client):
    response = await register(client, "alice")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


async def test_password_is_stored_hashed(client, session_factory):
    await register(client, "alice")
    async with session_factory() as db:
        stored = await db.scalar(select(User.password_hash).where(User.username == "alice"))
    assert stored != "secret123"
    assert stored.startswith("$argon2")


async def test_register_password_mismatch(client):
    response = await register(client, "alice", confirm_password="different456")
    assert response.status_code == 400
    assert "Passwords do not match" in response.text


async def test_register_short_username(client):
    response = await register(client, "ab")
    assert response.status_code == 400
    assert "at least 3 characters" in response.text


async def test_register_invalid_username_characters(client):
    response = await register(client, "bad name!")
    assert response.status_code == 400


async def test_register_duplicate_username(client):
    await register(client, "alice")
    response = await register(client, "alice", email="other@example.com")
    assert response.status_code == 400
    assert "Username is already taken" in response.text


async def test_register_duplicate_email_ignores_capital_letters(client):
    await register(client, "alice", email="alice@example.com")
    response = await register(client, "alice2", email="ALICE@Example.com")
    assert response.status_code == 400
    assert "Email is already registered" in response.text


async def test_login_success_sets_cookie(client):
    await register(client, "alice")
    response = await login(client, "alice@example.com")
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert client.cookies.get("access_token")


async def test_login_email_is_case_insensitive(client):
    await register(client, "alice")
    response = await login(client, "ALICE@EXAMPLE.COM")
    assert response.status_code == 303


async def test_login_wrong_password(client):
    await register(client, "alice")
    response = await login(client, "alice@example.com", password="wrongpassword")
    assert response.status_code == 400
    assert "Incorrect email or password" in response.text
    assert not client.cookies.get("access_token")


async def test_login_unknown_email(client):
    response = await login(client, "nobody@example.com")
    assert response.status_code == 400
    assert "Incorrect email or password" in response.text


async def test_logged_in_user_is_redirected_away_from_login_and_register(client):
    await register_and_login(client, "alice")
    for path in ("/login", "/register"):
        response = await client.get(path)
        assert response.status_code == 303
        assert response.headers["location"] == "/"


async def test_logout_logs_you_out(client):
    await register_and_login(client, "alice")
    assert (await client.get("/posts/new")).status_code == 200

    response = await client.post("/logout")
    assert response.status_code == 303

    after = await client.get("/posts/new")
    assert after.status_code == 303
    assert after.headers["location"] == "/login"


async def test_garbage_cookie_counts_as_visitor(client):
    client.cookies.set("access_token", "garbage")
    response = await client.get("/posts/new")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"