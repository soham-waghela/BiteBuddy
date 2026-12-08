import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Like
from tests.helpers import create_post, get_user_id, register_and_login


# ---------- Likes ----------

async def test_like_and_unlike(client, other_client):
    await register_and_login(client, "alice")
    await register_and_login(other_client, "bob")
    post_id = await create_post(client)

    response = await other_client.post(f"/posts/{post_id}/like")
    assert response.status_code == 303
    assert response.headers["location"] == f"/posts/{post_id}"
    page = await other_client.get(f"/posts/{post_id}")
    assert "<span>1 likes</span>" in page.text
    assert "Unlike" in page.text

    await other_client.post(f"/posts/{post_id}/like")  # second click = unlike
    page = await other_client.get(f"/posts/{post_id}")
    assert "<span>0 likes</span>" in page.text


async def test_author_can_like_own_post(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)
    await client.post(f"/posts/{post_id}/like")
    page = await client.get(f"/posts/{post_id}")
    assert "<span>1 likes</span>" in page.text


async def test_likes_from_two_users_are_both_counted(client, other_client):
    await register_and_login(client, "alice")
    await register_and_login(other_client, "bob")
    post_id = await create_post(client)

    await client.post(f"/posts/{post_id}/like")
    await other_client.post(f"/posts/{post_id}/like")

    page = await client.get(f"/posts/{post_id}")
    assert "<span>2 likes</span>" in page.text


async def test_visitor_cannot_like(client, other_client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)

    response = await other_client.post(f"/posts/{post_id}/like")  # nobody logged in
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    page = await client.get(f"/posts/{post_id}")
    assert "<span>0 likes</span>" in page.text


async def test_liking_a_missing_post_gives_404(client):
    await register_and_login(client, "alice")
    assert (await client.post("/posts/999/like")).status_code == 404


async def test_database_refuses_duplicate_likes(client, session_factory):
    await register_and_login(client, "alice")
    post_id = await create_post(client)
    alice_id = await get_user_id(session_factory, "alice")

    async with session_factory() as db:
        db.add(Like(user_id=alice_id, post_id=post_id))
        await db.commit()

    async with session_factory() as db:
        db.add(Like(user_id=alice_id, post_id=post_id))
        with pytest.raises(IntegrityError):
            await db.commit()


# ---------- Comments ----------

async def test_comment_is_saved_and_shown(client, other_client):
    await register_and_login(client, "alice")
    await register_and_login(other_client, "bob")
    post_id = await create_post(client)

    response = await other_client.post(f"/posts/{post_id}/comments", data={"body": "Looks tasty"})
    assert response.status_code == 303
    assert response.headers["location"] == f"/posts/{post_id}#comments"

    page = await client.get(f"/posts/{post_id}")
    assert "Looks tasty" in page.text
    assert "bob" in page.text
    assert "No comments yet" not in page.text


async def test_owner_can_comment_on_own_post(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)
    await client.post(f"/posts/{post_id}/comments", data={"body": "My own note"})
    page = await client.get(f"/posts/{post_id}")
    assert "My own note" in page.text


async def test_comments_are_shown_oldest_first(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)
    await client.post(f"/posts/{post_id}/comments", data={"body": "first comment"})
    await client.post(f"/posts/{post_id}/comments", data={"body": "second comment"})

    text = (await client.get(f"/posts/{post_id}")).text
    assert text.index("first comment") < text.index("second comment")


async def test_visitor_cannot_comment(client, other_client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)

    response = await other_client.post(f"/posts/{post_id}/comments", data={"body": "Hello"})
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    page = await client.get(f"/posts/{post_id}")
    assert "No comments yet" in page.text


async def test_comment_of_only_spaces_is_ignored(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)
    response = await client.post(f"/posts/{post_id}/comments", data={"body": "     "})
    assert response.status_code == 303
    page = await client.get(f"/posts/{post_id}")
    assert "No comments yet" in page.text


async def test_html_in_comment_is_escaped(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)
    await client.post(f"/posts/{post_id}/comments", data={"body": "<script>alert(1)</script>"})
    text = (await client.get(f"/posts/{post_id}")).text
    assert "&lt;script&gt;" in text
    assert "<script>alert(1)</script>" not in text


async def test_commenting_on_a_missing_post_gives_404(client):
    await register_and_login(client, "alice")
    response = await client.post("/posts/999/comments", data={"body": "Hello"})
    assert response.status_code == 404