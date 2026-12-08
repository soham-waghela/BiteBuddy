from tests.helpers import create_post, register_and_login


async def test_home_page_is_empty_at_first(client):
    response = await client.get("/")
    assert response.status_code == 200
    assert "No recipes yet" in response.text


async def test_visitor_is_redirected_from_new_post_page(client):
    response = await client.get("/posts/new")
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


async def test_visitor_cannot_create_post(client):
    response = await client.post(
        "/posts/new",
        data={"title": "Sneaky", "food_type": "veg", "ingredients": "x", "steps": "y"},
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    assert (await client.get("/posts/1")).status_code == 404


async def test_create_and_view_post(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client, title="Paneer curry")
    response = await client.get(f"/posts/{post_id}")
    assert response.status_code == 200
    assert "Paneer curry" in response.text
    assert "by alice" in response.text


async def test_visitor_can_view_post_but_not_like_or_comment(client, other_client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)

    response = await other_client.get(f"/posts/{post_id}")  # nobody logged in here
    assert response.status_code == 200
    assert "to like or comment" in response.text
    assert f"/posts/{post_id}/like" not in response.text
    assert 'name="body"' not in response.text


async def test_logged_in_user_sees_like_button_and_comment_box(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)
    response = await client.get(f"/posts/{post_id}")
    assert "to like or comment" not in response.text
    assert f"/posts/{post_id}/like" in response.text
    assert 'name="body"' in response.text


async def test_short_title_is_rejected(client):
    await register_and_login(client, "alice")
    response = await client.post(
        "/posts/new",
        data={"title": "ab", "food_type": "veg", "ingredients": "x", "steps": "y"},
    )
    assert response.status_code == 400
    assert "at least 3 characters" in response.text
    assert (await client.get("/posts/1")).status_code == 404


async def test_title_of_only_spaces_is_rejected(client):
    await register_and_login(client, "alice")
    response = await client.post(
        "/posts/new",
        data={"title": "     ", "food_type": "veg", "ingredients": "x", "steps": "y"},
    )
    assert response.status_code == 400


async def test_missing_post_gives_404(client):
    assert (await client.get("/posts/999")).status_code == 404


async def test_html_in_recipe_is_escaped(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client, ingredients="<b>test</b>")
    response = await client.get(f"/posts/{post_id}")
    assert "&lt;b&gt;test&lt;/b&gt;" in response.text
    assert "<b>test</b>" not in response.text


async def test_only_the_owner_sees_edit_and_delete_buttons(client, other_client):
    await register_and_login(client, "alice")
    await register_and_login(other_client, "bob")
    post_id = await create_post(client)

    owner_view = await client.get(f"/posts/{post_id}")
    assert f"/posts/{post_id}/edit" in owner_view.text
    assert f"/posts/{post_id}/delete" in owner_view.text

    other_view = await other_client.get(f"/posts/{post_id}")
    assert f"/posts/{post_id}/edit" not in other_view.text
    assert f"/posts/{post_id}/delete" not in other_view.text


async def test_owner_can_open_prefilled_edit_page(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client, title="Paneer curry")
    response = await client.get(f"/posts/{post_id}/edit")
    assert response.status_code == 200
    assert "Edit recipe" in response.text
    assert 'value="Paneer curry"' in response.text


async def test_owner_can_edit_post(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client, title="Paneer curry", food_type="veg")

    response = await client.post(
        f"/posts/{post_id}/edit",
        data={
            "title": "Chicken curry",
            "food_type": "non-veg",
            "ingredients": "Chicken",
            "steps": "Cook",
        },
    )
    assert response.status_code == 303
    assert response.headers["location"] == f"/posts/{post_id}"

    page = await client.get(f"/posts/{post_id}")
    assert "Chicken curry" in page.text
    assert "Paneer curry" not in page.text
    assert "badge-nonveg" in page.text


async def test_invalid_edit_is_rejected_and_changes_nothing(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client, title="Paneer curry")

    response = await client.post(
        f"/posts/{post_id}/edit",
        data={"title": "ab", "food_type": "veg", "ingredients": "x", "steps": "y"},
    )
    assert response.status_code == 400
    assert "at least 3 characters" in response.text

    page = await client.get(f"/posts/{post_id}")
    assert "Paneer curry" in page.text


async def test_other_user_cannot_edit_post(client, other_client):
    await register_and_login(client, "alice")
    await register_and_login(other_client, "bob")
    post_id = await create_post(client, title="Paneer curry")

    assert (await other_client.get(f"/posts/{post_id}/edit")).status_code == 403
    response = await other_client.post(
        f"/posts/{post_id}/edit",
        data={"title": "Hacked", "food_type": "veg", "ingredients": "x", "steps": "y"},
    )
    assert response.status_code == 403

    page = await client.get(f"/posts/{post_id}")
    assert "Paneer curry" in page.text
    assert "Hacked" not in page.text


async def test_other_user_cannot_delete_post(client, other_client):
    await register_and_login(client, "alice")
    await register_and_login(other_client, "bob")
    post_id = await create_post(client)

    response = await other_client.post(f"/posts/{post_id}/delete")
    assert response.status_code == 403
    assert (await client.get(f"/posts/{post_id}")).status_code == 200


async def test_visitor_cannot_delete_post(client, other_client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)

    response = await other_client.post(f"/posts/{post_id}/delete")  # nobody logged in
    assert response.status_code == 303
    assert response.headers["location"] == "/login"
    assert (await client.get(f"/posts/{post_id}")).status_code == 200


async def test_owner_can_delete_post(client):
    await register_and_login(client, "alice")
    post_id = await create_post(client)

    response = await client.post(f"/posts/{post_id}/delete")
    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert (await client.get(f"/posts/{post_id}")).status_code == 404


async def test_editing_or_deleting_a_missing_post_gives_404(client):
    await register_and_login(client, "alice")
    assert (await client.get("/posts/999/edit")).status_code == 404
    assert (await client.post("/posts/999/delete")).status_code == 404