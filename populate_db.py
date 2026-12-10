import asyncio
import random
import sys

import httpx
from sqlalchemy import delete, func, select

from app import models
from app.database import SessionLocal, engine
from app.main import app

BASE_URL = "http://test"

USERS = [
    {"username": "soham_w", "email": "soham@example.com", "password": "TestPassword1!"},
    {"username": "asha_cooks", "email": "asha@example.com", "password": "TestPassword2!"},
    {"username": "ravi_k", "email": "ravi@example.com", "password": "TestPassword3!"},
    {"username": "meera_s", "email": "meera@example.com", "password": "TestPassword4!"},
    {"username": "kabir_eats", "email": "kabir@example.com", "password": "TestPassword5!"},
    {"username": "neha_bakes", "email": "neha@example.com", "password": "TestPassword6!"},
]

# Veg and non-veg are alternated so the feed looks mixed.
# Recipes are handed out to the users above in turn.
RECIPES = [
    {
        "title": "Paneer butter masala",
        "veg": True,
        "ingredients": ["250 g paneer, cubed", "3 tomatoes, pureed", "2 tbsp butter", "1 onion, chopped", "2 tbsp cream", "1 tsp garam masala", "1 tsp kasuri methi"],
        "steps": ["Melt the butter and fry the onion until soft.", "Add the tomato puree and spices, and simmer for 10 minutes.", "Stir in the paneer and cook for 5 minutes.", "Finish with cream and crushed kasuri methi."],
    },
    {
        "title": "Chicken biryani",
        "veg": False,
        "ingredients": ["500 g chicken", "2 cups basmati rice", "2 onions, sliced and fried", "1 cup yogurt", "2 tbsp biryani masala", "Mint and coriander leaves", "Saffron soaked in milk"],
        "steps": ["Marinate the chicken in yogurt and masala for 1 hour.", "Parboil the rice with whole spices until 70 percent cooked.", "Layer the chicken, rice, fried onions and herbs in a heavy pot.", "Pour the saffron milk on top and cook on low heat for 25 minutes."],
    },
    {
        "title": "Masala dosa",
        "veg": True,
        "ingredients": ["2 cups dosa batter", "3 potatoes, boiled", "1 onion, sliced", "1 tsp mustard seeds", "Curry leaves", "1/2 tsp turmeric", "Oil or ghee"],
        "steps": ["Temper mustard seeds and curry leaves, then fry the onion.", "Add turmeric and the mashed potatoes, and mix well.", "Spread the batter thin on a hot tawa and drizzle with oil.", "Fill with the potato masala and fold when crisp."],
    },
    {
        "title": "Butter chicken",
        "veg": False,
        "ingredients": ["500 g boneless chicken", "1 cup tomato puree", "3 tbsp butter", "1/2 cup cream", "1 tbsp ginger garlic paste", "1 tsp Kashmiri chilli powder", "1 tsp garam masala"],
        "steps": ["Marinate the chicken with ginger garlic paste, chilli and yogurt.", "Grill or pan-fry the chicken until lightly charred.", "Cook the tomato puree with butter and spices for 10 minutes.", "Add the chicken and cream, and simmer for 8 minutes."],
    },
    {
        "title": "Dal tadka",
        "veg": True,
        "ingredients": ["1 cup toor dal", "1 tomato, chopped", "1/2 tsp turmeric", "2 tbsp ghee", "1 tsp cumin seeds", "4 garlic cloves, sliced", "2 dried red chillies"],
        "steps": ["Pressure cook the dal with turmeric and salt until soft.", "Mash lightly and add the chopped tomato.", "Heat the ghee and fry cumin, garlic and chillies.", "Pour the tadka over the dal and serve with rice."],
    },
    {
        "title": "Egg curry",
        "veg": False,
        "ingredients": ["6 eggs, boiled", "2 onions, chopped", "2 tomatoes, chopped", "1 tsp ginger garlic paste", "1 tsp coriander powder", "1/2 tsp turmeric", "Coriander leaves"],
        "steps": ["Fry the onions until golden brown.", "Add the ginger garlic paste, tomatoes and spices, and cook to a thick gravy.", "Add a cup of water and simmer for 5 minutes.", "Slip in the halved eggs and garnish with coriander."],
    },
    {
        "title": "Palak paneer",
        "veg": True,
        "ingredients": ["2 bunches spinach", "200 g paneer, cubed", "1 onion, chopped", "2 green chillies", "4 garlic cloves", "1 tsp cumin seeds", "2 tbsp cream"],
        "steps": ["Blanch the spinach for 2 minutes and blend with chillies into a puree.", "Fry cumin, garlic and onion in a pan.", "Add the spinach puree and cook for 5 minutes.", "Add the paneer and cream, and simmer briefly."],
    },
    {
        "title": "Goan fish curry",
        "veg": False,
        "ingredients": ["500 g fish pieces", "1 cup grated coconut", "6 dried Kashmiri chillies", "1 tbsp tamarind pulp", "1 onion, sliced", "1 tsp turmeric", "Coconut oil"],
        "steps": ["Grind the coconut and chillies into a smooth paste.", "Fry the onion in coconut oil, then add the paste and water.", "Add tamarind pulp, turmeric and salt, and bring to a boil.", "Add the fish and simmer gently for 8 minutes."],
    },
    {
        "title": "Veg pulao",
        "veg": True,
        "ingredients": ["1 cup basmati rice", "1 cup mixed vegetables", "1 onion, sliced", "2 tbsp ghee", "1 bay leaf", "4 cloves", "1 tsp cumin seeds"],
        "steps": ["Wash and soak the rice for 20 minutes.", "Fry the whole spices and onion in ghee.", "Add the vegetables and rice, and sauté for 2 minutes.", "Add 2 cups of water and cook covered until the rice is fluffy."],
    },
    {
        "title": "Mutton rogan josh",
        "veg": False,
        "ingredients": ["500 g mutton", "1 cup yogurt", "2 tbsp mustard oil", "2 tsp Kashmiri chilli powder", "1 tsp fennel powder", "1 tsp ginger powder", "4 cardamom pods"],
        "steps": ["Heat the mustard oil and fry the whole spices.", "Brown the mutton, then add the chilli, fennel and ginger powders.", "Whisk in the yogurt a little at a time.", "Cover and cook on low heat until the mutton is tender."],
    },
    {
        "title": "Chole bhature",
        "veg": True,
        "ingredients": ["1 cup chickpeas, soaked overnight", "2 onions, chopped", "2 tomatoes, pureed", "2 tbsp chole masala", "2 cups flour", "1/2 cup yogurt", "Oil for frying"],
        "steps": ["Pressure cook the chickpeas until soft.", "Cook the onions, tomatoes and chole masala into a thick base.", "Add the chickpeas and simmer for 15 minutes.", "Knead the flour with yogurt, rest it, and fry rolled bhature until puffed."],
    },
    {
        "title": "Chicken tikka",
        "veg": False,
        "ingredients": ["500 g boneless chicken", "1/2 cup thick yogurt", "1 tbsp ginger garlic paste", "1 tbsp lemon juice", "1 tsp chilli powder", "1 tsp garam masala", "Butter for basting"],
        "steps": ["Mix the yogurt, paste, lemon juice and spices.", "Coat the chicken and marinate for at least 2 hours.", "Thread onto skewers and grill or bake at high heat.", "Baste with butter and serve with mint chutney."],
    },
    {
        "title": "Aloo paratha",
        "veg": True,
        "ingredients": ["2 cups wheat flour", "3 potatoes, boiled and mashed", "1 green chilli, chopped", "1 tsp cumin powder", "1 tsp chaat masala", "Coriander leaves", "Ghee"],
        "steps": ["Knead the flour into a soft dough.", "Mix the mashed potatoes with the chilli, spices and coriander.", "Stuff a ball of filling inside a dough ball and roll it out.", "Cook on a hot tawa with ghee until golden on both sides."],
    },
    {
        "title": "Prawn masala",
        "veg": False,
        "ingredients": ["400 g prawns, cleaned", "2 onions, chopped", "2 tomatoes, chopped", "1 tbsp ginger garlic paste", "1 tsp red chilli powder", "1/2 tsp turmeric", "Coriander leaves"],
        "steps": ["Fry the onions until golden and add the ginger garlic paste.", "Add the tomatoes and spices, and cook until the oil separates.", "Add the prawns and cook for 5 minutes, no longer.", "Garnish with coriander."],
    },
    {
        "title": "Vegetable upma",
        "veg": True,
        "ingredients": ["1 cup semolina", "1 carrot, diced", "1/4 cup peas", "1 onion, chopped", "1 tsp mustard seeds", "Curry leaves", "2 cups hot water"],
        "steps": ["Dry roast the semolina until fragrant and set it aside.", "Temper mustard seeds and curry leaves, then add the onion and vegetables.", "Pour in the hot water and bring to a boil.", "Add the semolina slowly while stirring, then cover for 3 minutes."],
    },
    {
        "title": "Keema pav",
        "veg": False,
        "ingredients": ["400 g minced mutton", "2 onions, chopped", "2 tomatoes, chopped", "1 cup green peas", "1 tbsp ginger garlic paste", "2 tsp pav bhaji masala", "Pav buns and butter"],
        "steps": ["Fry the onions and ginger garlic paste until brown.", "Add the tomatoes, masala and minced meat, and cook for 20 minutes.", "Stir in the peas and cook for 5 more minutes.", "Toast the pav in butter and serve alongside."],
    },
    {
        "title": "Rajma chawal",
        "veg": True,
        "ingredients": ["1 cup kidney beans, soaked overnight", "2 onions, chopped", "2 tomatoes, pureed", "1 tbsp ginger garlic paste", "2 tsp rajma masala", "2 tbsp oil", "Cooked rice to serve"],
        "steps": ["Pressure cook the beans until soft.", "Fry the onions, add the paste and then the tomato puree.", "Add the spices and cook until thick.", "Add the beans with a little water and simmer for 15 minutes."],
    },
    {
        "title": "Chicken fried rice",
        "veg": False,
        "ingredients": ["2 cups cooked rice, cooled", "200 g chicken, diced", "2 eggs", "1 carrot, diced", "3 spring onions", "2 tbsp soy sauce", "1 tsp pepper"],
        "steps": ["Stir-fry the chicken on high heat until cooked.", "Scramble the eggs in the same pan and push to the side.", "Add the vegetables, then the rice, and toss on high heat.", "Season with soy sauce and pepper, and top with spring onion."],
    },
    {
        "title": "Poha",
        "veg": True,
        "ingredients": ["2 cups thick poha", "1 onion, chopped", "1 potato, diced small", "1/4 cup peanuts", "1 tsp mustard seeds", "1/2 tsp turmeric", "Lemon and coriander"],
        "steps": ["Rinse the poha lightly and let it rest.", "Fry the peanuts, then temper the mustard seeds.", "Cook the onion and potato with turmeric until soft.", "Add the poha and salt, mix gently, and finish with lemon and coriander."],
    },
    {
        "title": "Egg bhurji",
        "veg": False,
        "ingredients": ["4 eggs", "1 onion, finely chopped", "1 tomato, chopped", "1 green chilli", "1/2 tsp turmeric", "1 tsp butter", "Coriander leaves"],
        "steps": ["Melt the butter and fry the onion and chilli.", "Add the tomato and turmeric, and cook until soft.", "Pour in the beaten eggs and scramble on low heat.", "Garnish with coriander and serve with pav or roti."],
    },
]

COMMENTS = [
    "Made this last night and it came out great.",
    "Simple and tasty. Thanks for sharing!",
    "I added a little extra chilli and loved it.",
    "My family asked for seconds.",
    "Does this work with less oil?",
    "Perfect for a weekend lunch.",
    "The steps were easy to follow.",
    "Bookmarking this one for later.",
    "Tried it with a few changes and it was still good.",
    "Tastes just like home.",
    "Great recipe, will cook it again.",
    "Worked well the first time I tried it.",
]


def check_redirect(response, what):
    if response.status_code != 303:
        raise RuntimeError(f"{what} failed ({response.status_code}): {response.text[:300]}")


def make_client():
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=BASE_URL)


def confirm():
    if "--yes" in sys.argv:
        return True
    print("This will DELETE all existing users, recipes, likes and comments.")
    return input("Type yes to continue: ").strip().lower() == "yes"


async def clear_existing_data():
    async with SessionLocal() as db:
        await db.execute(delete(models.Like))
        await db.execute(delete(models.Comment))
        await db.execute(delete(models.Post))
        await db.execute(delete(models.User))
        await db.commit()
    print("Cleared existing data")


async def register_and_login(client, user):
    response = await client.post(
        "/register",
        data={
            "username": user["username"],
            "email": user["email"],
            "password": user["password"],
            "confirm_password": user["password"],
        },
    )
    check_redirect(response, f"Registering {user['username']}")

    response = await client.post(
        "/login",
        data={"email": user["email"], "password": user["password"]},
    )
    check_redirect(response, f"Logging in {user['username']}")


async def create_recipe(client, recipe):
    response = await client.post(
        "/posts/new",
        data={
            "title": recipe["title"],
            "food_type": "veg" if recipe["veg"] else "non-veg",
            "ingredients": "\n".join(recipe["ingredients"]),
            "steps": "\n".join(recipe["steps"]),
        },
    )
    check_redirect(response, f"Creating '{recipe['title']}'")
    return int(response.headers["location"].rsplit("/", 1)[1])


async def print_summary():
    async with SessionLocal() as db:
        for label, model in [
            ("users", models.User),
            ("recipes", models.Post),
            ("likes", models.Like),
            ("comments", models.Comment),
        ]:
            count = await db.scalar(select(func.count()).select_from(model))
            print(f"  {count} {label}")


async def populate():
    if not confirm():
        print("Cancelled. Nothing was changed.")
        return

    await clear_existing_data()
    clients = {}

    try:
        print(f"\nCreating {len(USERS)} users...")
        for user in USERS:
            client = make_client()
            await register_and_login(client, user)
            clients[user["username"]] = client
            print(f"  Created: {user['username']}")

        names = list(clients)

        print(f"\nCreating {len(RECIPES)} recipes...")
        created = []
        for i, recipe in enumerate(RECIPES):
            author = names[i % len(names)]
            post_id = await create_recipe(clients[author], recipe)
            created.append((post_id, author))
            print(f"  Created: {recipe['title']} (by {author})")

        print("\nAdding likes and comments...")
        rng = random.Random(42)
        for post_id, author in created:
            others = [name for name in names if name != author]
            for liker in rng.sample(others, rng.randint(0, len(others))):
                response = await clients[liker].post(f"/posts/{post_id}/like")
                check_redirect(response, "Liking a recipe")
            for commenter in rng.sample(names, rng.randint(0, 3)):
                response = await clients[commenter].post(
                    f"/posts/{post_id}/comments",
                    data={"body": rng.choice(COMMENTS)},
                )
                check_redirect(response, "Commenting on a recipe")

        print("\nDone!")
        await print_summary()
        print("\nYou can log in with any of these, for example:")
        print(f"  {USERS[0]['email']}  /  {USERS[0]['password']}")
    finally:
        for client in clients.values():
            await client.aclose()
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(populate())