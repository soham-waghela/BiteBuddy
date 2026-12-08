from app.routers.pages import PAGE_SIZE
from tests.helpers import create_post, register_and_login


async def make_three_recipes(client):
    await register_and_login(client, "alice")
    await create_post(client, title="Paneer butter masala", food_type="veg")
    await create_post(client, title="Chicken biryani", food_type="non-veg")
    await create_post(client, title="Masala dosa", food_type="veg")


async def test_veg_filter(client):
    await make_three_recipes(client)
    text = (await client.get("/", params={"type": "veg"})).text
    assert "Paneer butter masala" in text
    assert "Masala dosa" in text
    assert "Chicken biryani" not in text


async def test_non_veg_filter(client):
    await make_three_recipes(client)
    text = (await client.get("/", params={"type": "non-veg"})).text
    assert "Chicken biryani" in text
    assert "Paneer butter masala" not in text
    assert "Masala dosa" not in text


async def test_search_ignores_capital_letters(client):
    await make_three_recipes(client)
    for query in ("masala", "MASALA"):
        text = (await client.get("/", params={"q": query})).text
        assert "Paneer butter masala" in text
        assert "Masala dosa" in text
        assert "Chicken biryani" not in text


async def test_search_and_filter_work_together(client):
    await make_three_recipes(client)
    text = (await client.get("/", params={"q": "biryani", "type": "veg"})).text
    assert "Chicken biryani" not in text
    assert "No recipes match" in text

    text = (await client.get("/", params={"q": "masala", "type": "non-veg"})).text
    assert "No recipes match" in text


async def test_search_with_no_matches(client):
    await make_three_recipes(client)
    text = (await client.get("/", params={"q": "zzzz"})).text
    assert "No recipes match" in text


async def test_percent_sign_is_searched_literally(client):
    await make_three_recipes(client)
    text = (await client.get("/", params={"q": "%"})).text
    assert "No recipes match" in text


async def test_unknown_filter_value_shows_everything(client):
    await make_three_recipes(client)
    text = (await client.get("/", params={"type": "banana"})).text
    assert "Paneer butter masala" in text
    assert "Chicken biryani" in text
    assert "Masala dosa" in text


async def test_pagination(client):
    await register_and_login(client, "alice")
    for i in range(PAGE_SIZE + 1):
        await create_post(client, title=f"Recipe {i}")

    page_one = (await client.get("/")).text
    assert "Page 1 of 2" in page_one
    assert "Recipe 0" not in page_one  # the oldest recipe is pushed to page 2

    page_two = (await client.get("/", params={"page": 2})).text
    assert "Page 2 of 2" in page_two
    assert "Recipe 0" in page_two

    way_too_far = (await client.get("/", params={"page": 999})).text
    assert "Page 2 of 2" in way_too_far

    assert (await client.get("/", params={"page": 0})).status_code == 422