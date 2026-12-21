# EventFlow

Acme employees can browse training sessions, organize events and reserve seats.
This is a local coursework app. Signup is open and does not verify employment.

## Windows quick start

Install Python 3.12 and Docker Desktop with Linux containers. Start Docker Desktop.
In the generated EventFlow folder, open PowerShell or the PyCharm terminal.

    python setup_env.py
    docker compose up --build -d api
    docker compose logs api

Open http://127.0.0.1:8000/ for the dashboard and http://127.0.0.1:8000/docs for Swagger.
Use Sign in, then Create account. A refresh clears the in-memory token.
PostgreSQL uses a persistent Docker volume. Keep .env private and retain it for restarts.
The setup script creates secrets only if .env is absent. The public ZIP excludes .env.
After editing Python or HTML, repeat the build command.

## Tests

    docker compose --profile test run --rm --build tests

The test service uses a separate ephemeral PostgreSQL database. Check pytest's
exit code and summary before reporting results. Tests cover CRUD, permissions,
validation, authentication, filters, duplicate seats, cancellation and concurrent
booking. Stop the services with the following command, which preserves app data.

    docker compose --profile test down

## Native PyCharm alternative

Create a Python 3.12 virtual environment. Install PostgreSQL and create databases
eventflow and eventflow_test owned by a local development role. Run the following.

    python -m pip install -r requirements.txt
    python setup_env.py

Uncomment and adapt the two URLs from .env.example in .env, using your local
role and URL-encoded password. Use a separate database for tests. Then run

    python -m uvicorn main:app --reload

In another terminal with the same virtual environment run

    python -m pytest -v

## Structure and choices

main.py maps requests to services.py. schemas.py validates requests and limits
response fields. db.py provides one async session per request. models.py defines
PostgreSQL constraints. auth.py handles Argon2 passwords and one-hour JWTs.
index.html uses the same API as Swagger. Startup creates missing tables but
does not migrate existing schemas.

Public reads support skip (default 0), limit (1 to 100, default 10), partial
case-insensitive title and exact date. Only organizers can change their events.
Authenticated employees can see seat IDs and employee IDs. Only the attendee
can cancel. The event lock serializes bookings and capacity edits. A unique
event and user pair prevents duplicate seats. Deleting an event removes its seats.

See DEMO.md for request examples, submission evidence.
