# Task List: Health Check Endpoint

Add a `/health` endpoint to the Express API so the load balancer can probe service liveness.

## Tasks

- [ ] 1. Implement `GET /health` endpoint in the Express API returning `{ status: "ok", uptime, version }` with a 200 status code
- [ ] 2. Add an integration test covering the `/health` endpoint (200 response, correct JSON shape) — depends on Task 1
- [ ] 3. Update README with the new endpoint documentation and an example curl request — depends on Task 1

## Notes

- No database or schema changes required
- No frontend work required
- Endpoint must not require authentication
