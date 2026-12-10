# BiteBuddy

BiteBuddy is a recipe-sharing web app built with FastAPI. Create an account, publish recipes, discover recipes from other members, and interact with the community through likes and comments. The Discover page can also search recipes from Spoonacular.

## Features

- Register, log in, and log out.
- Create recipes with ingredients, steps, a vegetarian/non-vegetarian label, and an optional image.
- Browse and search community recipes; filter by vegetarian or non-vegetarian.
- View recipe details, edit or delete your own recipes, and like or comment on recipes.
- Search external recipes through Spoonacular and view their details. External recipes cannot be liked or commented on.

## Requirements

- Python 3.14 or newer
- [uv](https://docs.astral.sh/uv/)
- A Spoonacular API key to use external recipe discovery (optional)

## Setup

Run these commands from the repository root.

1. Install the project and its development dependencies:

   ```powershell
   uv sync
   ```

2. Create a local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Edit `.env`:

   ```dotenv
   SECRET_KEY=replace-this-with-a-long-random-secret
   DATABASE_URL=sqlite+aiosqlite:///./bitebuddy.db
   ACCESS_TOKEN_EXPIRE_MINUTES=60
   SPOONACULAR_API_KEY=
   ```

   Generate a secret with:

   ```powershell
   uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

   Use the generated value for `SECRET_KEY`. To enable external recipe discovery, set `SPOONACULAR_API_KEY` to your Spoonacular API key. If you leave it blank, the rest of the app can still be used, but Discover will report that it is not configured. Do not commit `.env` or share your API key.

4. Create or update the database schema:

   ```powershell
   uv run alembic upgrade head
   ```

## Run the application

Start the development server from the repository root:

```powershell
uv run fastapi dev app/main.py
```

Open the local address printed by FastAPI (usually <http://127.0.0.1:8000>). The main page shows community recipes. Register or log in to publish recipes and use member interactions.

## Run tests

```powershell
uv run pytest
```

The test suite uses an isolated in-memory SQLite database and fake Spoonacular responses; it does not need your real database or API key.

## Optional demo data

`populate_db.py` creates sample accounts, recipes, likes, and comments. **It first deletes all existing users, recipes, likes, and comments from the configured database.** Run it only against a database you are willing to reset:

```powershell
uv run python populate_db.py
```

The script asks for confirmation before changing data. Avoid `--yes` unless you intentionally want to skip that confirmation.

## Project layout

```text
app/
  routers/       FastAPI routes for authentication, posts, pages, and discovery
  templates/     Jinja2 HTML templates
  static/        CSS and JavaScript
  models.py      SQLAlchemy database models
  spoonacular.py Spoonacular API integration and in-memory caching
alembic/         Database migration configuration and revisions
tests/           Automated tests
media/           Uploaded recipe and avatar images
```