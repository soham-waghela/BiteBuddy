from urllib.parse import urlencode
from fastapi import APIRouter, Depends, HTTPException, Query, Request

from app.deps import get_current_user
from app.models import User
from app.templating import templates
from app.spoonacular import DiscoverError, RecipeNotFound, get_recipe, search_recipes

router = APIRouter(tags=["spoonacular API"])


@router.get("/discover")
async def discover_page(
    request: Request,
    page: int = Query(1, ge=1),
    q: str = Query("", max_length=100),
    food_type: str = Query("all", alias="type"),
    current_user: User | None = Depends(get_current_user)
):
    q = q.strip()
    if food_type not in ("veg", "non-veg"):
        food_type = "all"

    query_string = urlencode({"q": q, "type": food_type})

    try:
        data = await search_recipes(q, food_type, page)
    except DiscoverError as e:
        return templates.TemplateResponse(
            request,
            "discover.html",
            {
                "current_user": current_user,
                "error": str(e),
                "recipes": [],
                "page": 1,
                "total_pages": 1,
                "q": q,
                "food_type": food_type,
                "query_string": query_string
            },
            status_code=503
        )

    return templates.TemplateResponse(
        request,
        "discover.html",
        {
            "current_user": current_user,
            "error": None,
            "recipes": data["recipes"],
            "page": page,
            "total_pages": data["total_pages"],
            "total": data["total"],
            "q": q,
            "food_type": food_type,
            "query_string": query_string
        }
    )


@router.get("/discover/{recipe_id}")
async def discover_recipe_page(
    request: Request,
    recipe_id: int,
    current_user: User | None = Depends(get_current_user),
):
    try:
        recipe = await get_recipe(recipe_id)
    except RecipeNotFound as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except DiscoverError as e:
        return templates.TemplateResponse(
            request,
            "discover.html",
            {
                "current_user": current_user,
                "error": str(e),
                "recipes": [],
                "page": 1,
                "total_pages": 1,
                "q": "",
                "food_type": "all",
                "query_string": "q=&type=all",
            },
            status_code=503,
        )

    return templates.TemplateResponse(
        request,
        "discover_recipe.html",
        {"current_user": current_user, "recipe": recipe},
    )