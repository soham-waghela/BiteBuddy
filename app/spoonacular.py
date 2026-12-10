import logging
import math
import re
import time

import httpx

from app.config import settings

logger = logging.getLogger("bitebuddy.spoonacular")

BASE_URL = "https://api.spoonacular.com"
PAGE_SIZE = 12
MAX_PAGE = 76                    # their search allows an offset of at most 900
CACHE_SECONDS = 50 * 60          # their rule: keep data for 1 hour at most
MAX_CACHE_ENTRIES = 300
TIMEOUT_SECONDS = 8
VEG_DIET = "lacto-vegetarian"    # vegetarian without eggs (check the spelling in their Diets list)

EGG_WORD = re.compile(r"\beggs?\b", re.IGNORECASE)

_cache: dict = {}


class DiscoverError(Exception):
    """An error whose message is safe to show to visitors."""


class RecipeNotFound(DiscoverError):
    pass


# ---------- Small in-memory cache (kept for under an hour, never saved to the database) ----------

def clear_cache() -> None:
    _cache.clear()


def _prune() -> None:
    now = time.monotonic()
    expired = [key for key, (saved_at, _) in _cache.items() if now - saved_at > CACHE_SECONDS]
    for key in expired:
        del _cache[key]


def _put(key, value) -> None:
    _prune()
    if len(_cache) >= MAX_CACHE_ENTRIES:
        _cache.clear()
    _cache[key] = (time.monotonic(), value)


def _cached(key):
    entry = _cache.get(key)
    if entry is None:
        return None
    saved_at, value = entry
    if time.monotonic() - saved_at > CACHE_SECONDS:
        del _cache[key]
        return None
    return value


# ---------- Talking to the API ----------

async def _get(path: str, params: dict):
    """Calls Spoonacular. Never lets the API key reach logs or error pages."""
    if not settings.spoonacular_api_key:
        raise DiscoverError("Discover is not set up yet.")

    try:
        async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
            response = await client.get(
                f"{BASE_URL}{path}",
                params={**params, "apiKey": settings.spoonacular_api_key},
            )
    except httpx.HTTPError:
        # "from None" keeps the request address (which contains the key) out of the logs.
        raise DiscoverError("Discover is unavailable right now. Please try again in a moment.") from None

    if response.status_code == 402:
        raise DiscoverError("Discover has used up its free daily limit. Please try again tomorrow.")
    if response.status_code == 429:
        raise DiscoverError("Too many requests. Please wait a few seconds and try again.")
    if response.status_code == 404:
        raise RecipeNotFound("Recipe not found")
    if response.status_code != 200:
        logger.warning("spoonacular returned status %s for %s", response.status_code, path)
        raise DiscoverError("Discover is unavailable right now. Please try again in a moment.")

    try:
        return response.json()
    except ValueError:
        raise DiscoverError("Discover is unavailable right now. Please try again in a moment.") from None


# ---------- Keeping only the fields we use ----------

def _safe_url(url) -> str:
    if isinstance(url, str) and url.startswith(("https://", "http://")):
        return url
    return ""


def _clean_recipe(raw: dict) -> dict:
    items = raw.get("extendedIngredients") or []
    names = [item.get("name") or "" for item in items]
    ingredients = [
        (item.get("original") or item.get("name") or "").strip() for item in items
    ]

    steps = []
    for group in raw.get("analyzedInstructions") or []:
        for step in group.get("steps") or []:
            text = (step.get("step") or "").strip()
            if text:
                steps.append(text)

    # Their "vegetarian" allows eggs. We call a recipe Veg only if it is vegetarian
    # AND has no egg ingredient, to match how BiteBuddy's own recipes work.
    is_veg = bool(raw.get("vegetarian")) and not any(EGG_WORD.search(name) for name in names)

    return {
        "id": raw.get("id"),
        "title": raw.get("title") or "Untitled recipe",
        "image": _safe_url(raw.get("image")),
        "minutes": raw.get("readyInMinutes"),
        "servings": raw.get("servings"),
        "ingredients": [text for text in ingredients if text],
        "steps": steps,
        "is_veg": is_veg,
        "source_name": raw.get("sourceName") or raw.get("creditsText") or "",
        "source_url": _safe_url(raw.get("sourceUrl")),
    }


# ---------- What the pages call ----------

async def search_recipes(query: str, food_type: str, page: int) -> dict:
    query = query.strip()
    page = max(1, min(page, MAX_PAGE))

    key = ("search", query.lower(), food_type, page)
    cached = _cached(key)
    if cached is not None:
        return cached

    params = {
        "number": PAGE_SIZE,
        "offset": (page - 1) * PAGE_SIZE,
        "addRecipeInformation": "true",
        "addRecipeInstructions": "true",
        "instructionsRequired": "true",
    }
    if query:
        params["query"] = query
    else:
        params["sort"] = "popularity"
    if food_type == "veg":
        params["diet"] = VEG_DIET

    data = await _get("/recipes/complexSearch", params)

    recipes = [_clean_recipe(raw) for raw in data.get("results") or []]
    # Remember each recipe, so opening one doesn't cost another API call.
    for recipe in recipes:
        _put(("recipe", recipe["id"]), recipe)

    # The API has no "non-veg" option, so we keep the ones that are not Veg.
    if food_type == "veg":
        recipes = [recipe for recipe in recipes if recipe["is_veg"]]
    elif food_type == "non-veg":
        recipes = [recipe for recipe in recipes if not recipe["is_veg"]]

    total = data.get("totalResults") or 0
    result = {
        "recipes": recipes,
        "page": page,
        "total": total,
        "total_pages": min(max(1, math.ceil(total / PAGE_SIZE)), MAX_PAGE),
    }
    _put(key, result)
    return result


async def get_recipe(recipe_id: int) -> dict:
    cached = _cached(("recipe", recipe_id))
    if cached and cached["ingredients"] and cached["steps"]:
        return cached

    raw = await _get(f"/recipes/{recipe_id}/information", {"includeNutrition": "false"})
    recipe = _clean_recipe(raw)
    _put(("recipe", recipe_id), recipe)
    return recipe