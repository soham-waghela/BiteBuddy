import pytest

from app import spoonacular
from app.config import settings
from app.spoonacular import DiscoverError, RecipeNotFound


def raw_recipe(recipe_id, title, vegetarian, ingredients, source_url="https://example.com/recipe"):
    return {
        "id": recipe_id,
        "title": title,
        "image": f"https://img.spoonacular.com/recipes/{recipe_id}-312x231.jpg",
        "vegetarian": vegetarian,
        "readyInMinutes": 30,
        "servings": 2,
        "extendedIngredients": [{"name": name, "original": f"1 cup {name}"} for name in ingredients],
        "analyzedInstructions": [
            {
                "name": "",
                "steps": [
                    {"number": 1, "step": "Mix everything."},
                    {"number": 2, "step": "Cook until done."},
                ],
            }
        ],
        "sourceName": "Example Blog",
        "sourceUrl": source_url,
        "spoonacularSourceUrl": f"https://spoonacular.com/recipe-{recipe_id}",
    }


RECIPES = [
    raw_recipe(101, "Paneer Tikka", True, ["paneer", "yogurt"]),
    raw_recipe(102, "Chicken Curry", False, ["chicken", "onion"]),
    raw_recipe(103, "Egg Fried Rice", True, ["egg", "rice"]),
    raw_recipe(104, "Eggplant Parmesan", True, ["eggplant", "cheese"]),
    raw_recipe(105, "Odd Source Salad", True, ["lettuce"], source_url="javascript:alert(1)"),
    raw_recipe(106, "<script>alert(1)</script>", True, ["tomato"]),
]


class FakeApi:
    """Stands in for the real Spoonacular API."""

    def __init__(self):
        self.calls = []
        self.error = None
        self.original_get = None

    async def __call__(self, path, params):
        self.calls.append((path, dict(params)))
        if self.error:
            raise self.error
        if path == "/recipes/complexSearch":
            return {"results": RECIPES, "totalResults": 30}
        if path.endswith("/information"):
            recipe_id = int(path.split("/")[2])
            for recipe in RECIPES:
                if recipe["id"] == recipe_id:
                    return recipe
            raise RecipeNotFound("Recipe not found")
        raise AssertionError(f"Unexpected API call: {path}")

    def paths(self):
        return [path for path, _ in self.calls]


@pytest.fixture(autouse=True)
def fake_api(monkeypatch):
    spoonacular.clear_cache()
    fake = FakeApi()
    fake.original_get = spoonacular._get
    monkeypatch.setattr("app.spoonacular._get", fake)
    yield fake
    spoonacular.clear_cache()


async def test_visitor_can_browse_discover(client, fake_api):
    response = await client.get("/discover")
    assert response.status_code == 200
    assert "Paneer Tikka" in response.text
    assert "Chicken Curry" in response.text
    assert "spoonacular" in response.text
    params = fake_api.calls[-1][1]
    assert params["addRecipeInformation"] == "true"
    assert params["number"] == spoonacular.PAGE_SIZE


async def test_veg_filter_asks_for_the_veg_diet_and_hides_egg_recipes(client, fake_api):
    response = await client.get("/discover", params={"type": "veg"})
    assert fake_api.calls[-1][1]["diet"] == spoonacular.VEG_DIET
    assert "Paneer Tikka" in response.text
    assert "Eggplant Parmesan" in response.text   # "eggplant" is not an egg
    assert "Chicken Curry" not in response.text
    assert "Egg Fried Rice" not in response.text


async def test_non_veg_filter_keeps_only_non_veg_recipes(client, fake_api):
    response = await client.get("/discover", params={"type": "non-veg"})
    assert "diet" not in fake_api.calls[-1][1]
    assert "Chicken Curry" in response.text
    assert "Egg Fried Rice" in response.text
    assert "Paneer Tikka" not in response.text


async def test_search_text_is_sent_to_the_api(client, fake_api):
    await client.get("/discover", params={"q": "curry"})
    assert fake_api.calls[-1][1]["query"] == "curry"


async def test_repeated_searches_use_the_cache(client, fake_api):
    await client.get("/discover", params={"q": "curry"})
    await client.get("/discover", params={"q": "curry"})
    assert fake_api.paths().count("/recipes/complexSearch") == 1


async def test_opening_a_listed_recipe_costs_no_extra_call(client, fake_api):
    await client.get("/discover")
    response = await client.get("/discover/101")
    assert response.status_code == 200
    assert "1 cup paneer" in response.text
    assert "Mix everything." in response.text
    assert "Example Blog" in response.text
    assert "/recipes/101/information" not in fake_api.paths()


async def test_opening_an_unlisted_recipe_fetches_its_details(client, fake_api):
    response = await client.get("/discover/101")
    assert response.status_code == 200
    assert "Mix everything." in response.text
    assert "/recipes/101/information" in fake_api.paths()


async def test_unknown_recipe_gives_404(client):
    response = await client.get("/discover/999")
    assert response.status_code == 404


async def test_daily_limit_shows_a_friendly_message(client, fake_api):
    fake_api.error = DiscoverError("Discover has used up its free daily limit. Please try again tomorrow.")
    response = await client.get("/discover")
    assert response.status_code == 503
    assert "free daily limit" in response.text


async def test_missing_api_key_shows_a_friendly_message(client, fake_api, monkeypatch):
    monkeypatch.setattr("app.spoonacular._get", fake_api.original_get)
    monkeypatch.setattr(settings, "spoonacular_api_key", "")
    response = await client.get("/discover")
    assert response.status_code == 503
    assert "not set up" in response.text


async def test_unsafe_source_link_is_dropped(client):
    response = await client.get("/discover/105")
    assert response.status_code == 200
    assert "javascript:alert(1)" not in response.text


async def test_html_in_titles_is_escaped(client):
    response = await client.get("/discover")
    assert "&lt;script&gt;" in response.text
    assert "<script>alert(1)</script>" not in response.text


async def test_pagination_keeps_the_search_and_filter(client):
    response = await client.get("/discover", params={"q": "curry", "type": "veg"})
    assert "Page 1 of 3" in response.text
    assert "page=2" in response.text
    assert "q=curry" in response.text


async def test_page_number_is_limited_to_what_the_api_allows(client, fake_api):
    await client.get("/discover", params={"page": 999})
    assert fake_api.calls[-1][1]["offset"] <= 900


async def test_home_page_has_a_discover_button(client):
    response = await client.get("/")
    assert 'href="/discover"' in response.text