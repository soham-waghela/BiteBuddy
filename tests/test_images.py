import io

import pytest
from PIL import Image

from tests.helpers import create_post, register_and_login


@pytest.fixture(autouse=True)
def image_dir(tmp_path, monkeypatch):
    """Every test saves photos into a temporary folder instead of media/recipes."""
    folder = tmp_path / "recipes"
    monkeypatch.setattr("app.images.RECIPE_IMAGE_DIR", folder)
    return folder


def make_image(fmt="PNG", size=(300, 200)):
    buffer = io.BytesIO()
    Image.new("RGB", size, (200, 80, 40)).save(buffer, fmt)
    return buffer.getvalue()


def recipe_data(title="Paneer curry"):
    return {
        "title": title,
        "food_type": "veg",
        "ingredients": "Paneer\nTomato",
        "steps": "Chop\nCook",
    }


async def create_with_image(client, data, filename="pic.png", content_type="image/png", title="Paneer curry"):
    return await client.post(
        "/posts/new",
        data=recipe_data(title),
        files={"image": (filename, data, content_type)},
    )


def post_id_from(response):
    return int(response.headers["location"].rsplit("/", 1)[1])


def saved_files(folder):
    return list(folder.glob("*")) if folder.exists() else []


async def test_valid_image_is_saved_and_resized(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, make_image(size=(2400, 1200)))
    assert response.status_code == 303
    post_id = post_id_from(response)

    files = saved_files(image_dir)
    assert len(files) == 1
    assert files[0].suffix == ".jpg"
    with Image.open(files[0]) as saved:
        assert saved.format == "JPEG"
        assert saved.width == 1200
        assert saved.height == 600

    page = await client.get(f"/posts/{post_id}")
    assert f"/media/recipes/{files[0].name}" in page.text
    home = await client.get("/")
    assert f"/media/recipes/{files[0].name}" in home.text


async def test_recipe_without_image_still_works(client, image_dir):
    await register_and_login(client, "alice")
    post_id = await create_post(client)
    page = await client.get(f"/posts/{post_id}")
    assert page.status_code == 200
    assert "/media/recipes/" not in page.text
    assert saved_files(image_dir) == []


async def test_text_file_renamed_to_png_is_rejected(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, b"this is not an image")
    assert response.status_code == 400
    assert "not a valid image" in response.text
    assert saved_files(image_dir) == []
    assert (await client.get("/posts/1")).status_code == 404


async def test_gif_is_rejected(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, make_image("GIF"), "pic.gif", "image/gif")
    assert response.status_code == 400
    assert "PNG, JPG or WebP" in response.text
    assert saved_files(image_dir) == []


async def test_file_over_3mb_is_rejected(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, b"x" * (3 * 1024 * 1024 + 1))
    assert response.status_code == 400
    assert "3 MB" in response.text
    assert saved_files(image_dir) == []


async def test_bad_title_with_valid_image_saves_no_file(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, make_image(), title="ab")
    assert response.status_code == 400
    assert "at least 3 characters" in response.text
    assert saved_files(image_dir) == []


async def test_deleting_a_post_deletes_its_image_file(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, make_image())
    post_id = post_id_from(response)
    assert len(saved_files(image_dir)) == 1

    await client.post(f"/posts/{post_id}/delete")
    assert saved_files(image_dir) == []


async def test_editing_with_a_new_image_replaces_the_old_file(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, make_image())
    post_id = post_id_from(response)
    old_name = saved_files(image_dir)[0].name

    response = await client.post(
        f"/posts/{post_id}/edit",
        data=recipe_data(),
        files={"image": ("new.png", make_image(size=(400, 300)), "image/png")},
    )
    assert response.status_code == 303

    files = saved_files(image_dir)
    assert len(files) == 1
    assert files[0].name != old_name


async def test_remove_photo_checkbox_deletes_the_file(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, make_image())
    post_id = post_id_from(response)

    response = await client.post(
        f"/posts/{post_id}/edit",
        data={**recipe_data(), "remove_image": "1"},
    )
    assert response.status_code == 303
    assert saved_files(image_dir) == []
    page = await client.get(f"/posts/{post_id}")
    assert "/media/recipes/" not in page.text


async def test_bad_new_image_on_edit_keeps_the_old_one(client, image_dir):
    await register_and_login(client, "alice")
    response = await create_with_image(client, make_image())
    post_id = post_id_from(response)
    old_name = saved_files(image_dir)[0].name

    response = await client.post(
        f"/posts/{post_id}/edit",
        data=recipe_data(),
        files={"image": ("bad.png", b"not an image", "image/png")},
    )
    assert response.status_code == 400
    assert "not a valid image" in response.text
    files = saved_files(image_dir)
    assert len(files) == 1
    assert files[0].name == old_name