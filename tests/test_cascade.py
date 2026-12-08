from app.models import Comment, Like, Post, User
from tests.helpers import count_rows, create_post, get_user_id, register_and_login


async def test_deleting_a_post_removes_its_likes_and_comments(client, other_client, session_factory):
    await register_and_login(client, "alice")
    await register_and_login(other_client, "bob")
    post_id = await create_post(client)

    await other_client.post(f"/posts/{post_id}/like")
    await other_client.post(f"/posts/{post_id}/comments", data={"body": "Nice"})
    assert await count_rows(session_factory, Like, post_id=post_id) == 1
    assert await count_rows(session_factory, Comment, post_id=post_id) == 1

    response = await client.post(f"/posts/{post_id}/delete")
    assert response.status_code == 303

    assert await count_rows(session_factory, Post, id=post_id) == 0
    assert await count_rows(session_factory, Like, post_id=post_id) == 0
    assert await count_rows(session_factory, Comment, post_id=post_id) == 0


async def test_deleting_a_user_removes_their_posts_likes_and_comments(client, other_client, session_factory):
    await register_and_login(client, "alice")
    await register_and_login(other_client, "bob")
    alice_post = await create_post(client, title="Alice recipe")
    bob_post = await create_post(other_client, title="Bob recipe")

    await other_client.post(f"/posts/{alice_post}/like")
    await other_client.post(f"/posts/{alice_post}/comments", data={"body": "Bob on Alice"})
    await client.post(f"/posts/{bob_post}/like")
    await client.post(f"/posts/{bob_post}/comments", data={"body": "Alice on Bob"})

    alice_id = await get_user_id(session_factory, "alice")
    bob_id = await get_user_id(session_factory, "bob")

    async with session_factory() as db:
        alice = await db.get(User, alice_id)
        await db.delete(alice)
        await db.commit()

    # Everything Alice owns is gone
    assert await count_rows(session_factory, User, id=alice_id) == 0
    assert await count_rows(session_factory, Post, author_id=alice_id) == 0
    assert await count_rows(session_factory, Like, user_id=alice_id) == 0
    assert await count_rows(session_factory, Comment, user_id=alice_id) == 0
    # Likes and comments that other people left on Alice's post go with it
    assert await count_rows(session_factory, Like, post_id=alice_post) == 0
    assert await count_rows(session_factory, Comment, post_id=alice_post) == 0
    # Bob and his recipe are untouched
    assert await count_rows(session_factory, User, id=bob_id) == 1
    assert await count_rows(session_factory, Post, id=bob_post) == 1