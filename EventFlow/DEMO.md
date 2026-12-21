# Recording and submission checklist

Introduce the Acme booking problem, then trace a request through main, schemas,
services, models and db. Explain the JWT subject, the row lock, the unique
constraint and why a transaction must commit before another booking can proceed.

## Swagger walkthrough

Use Try it out and Execute. Capture each successful request and status in a
separate screenshot. Use disposable credentials and redact tokens, Authorization
headers and passwords in all shared evidence.

1. POST /auth/signup with {"name":"Amina","email":"amina@example.com","password":"DemoOnly-1234"} expects 201.
2. POST /auth/login with the same email and password, omitting name, expects 200.
   Copy access_token into Authorize without a Bearer prefix.
3. POST /events with {"title":"Python workshop","description":"Build APIs","location":"Lahore","event_date":"2027-01-15","max_capacity":1} expects 201. Record the event ID.
4. GET /events?title=PYTH&date=2027-01-15&skip=0&limit=10 expects 200. Show public access.
5. GET /events/{id} expects 200. Use the actual event ID in all event paths.
6. PUT /events/{id} with the full event body and a changed location expects 200.
7. POST /events/{id}/registrations with {"attending":true} expects 201. Save the returned registration ID. Repeat for 409.
8. GET /events/{id}/registrations expects 200. Show pagination.
9. Use a second account and token to demonstrate 409 for a full event.
   Restore Amina's token. DELETE /registrations/{id} with the registration ID expects 204.
10. DELETE /events/{id} expects 204. Try booking that deleted event for 404.
    Show capacity zero for 422 and a valid event creation without a token for 401.

Before deleting, demonstrate persistence by running these read-only queries.

    docker compose exec db psql -U postgres -d eventflow -c "SELECT * FROM events;"
    docker compose exec db psql -U postgres -d eventflow -c "SELECT * FROM registrations;"

Show the frontend, test run, Git history and key decisions on screen.
Explain how the last-seat test works. Use your own words.

