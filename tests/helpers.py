from sqlalchemy import func, select

from app.models import User


async def register(client, username="alice", email=None, password="secret123", confirm_password=None):
    return await client.post(
        "/register",
        data={
            "username": username,
            "email": email or f"{username}@example.com",
            "password": password,
            "confirm_password": confirm_password or password,
        },
    )


async def login(client, email, password="secret123"):
    return await client.post("/login", data={"email": email, "password": password})


async def register_and_login(client, username="alice", password="secret123"):
    response = await register(client, username, password=password)
    assert response.status_code == 303
    response = await login(client, f"{username}@example.com", password)
    assert response.status_code == 303
    return response


async def create_post(
    client,
    title="Paneer curry",
    food_type="veg",
    ingredients="Paneer\nTomato",
    steps="Chop\nCook",
):
    """Creates a recipe and returns its id."""
    response = await client.post(
        "/posts/new",
        data={
            "title": title,
            "food_type": food_type,
            "ingredients": ingredients,
            "steps": steps,
        },
    )
    assert response.status_code == 303
    return int(response.headers["location"].rsplit("/", 1)[1])


async def get_user_id(session_factory, username):
    async with session_factory() as db:
        return await db.scalar(select(User.id).where(User.username == username))


async def count_rows(session_factory, model, **filters):
    """Counts rows in a table, for example count_rows(session_factory, Like, user_id=1)."""
    async with session_factory() as db:
        statement = select(func.count()).select_from(model)
        for field, value in filters.items():
            statement = statement.where(getattr(model, field) == value)
        return await db.scalar(statement)