# Task List: Analytics Dashboard Feature

Add a usage analytics dashboard so workspace admins can see event volume, active users, and top workflows over time.

## Tasks

- [ ] 1. Design and migrate database schema: `analytics_events` table plus daily rollup table with indexes on `(workspace_id, occurred_at)`
- [ ] 2. Implement `GET /api/analytics/summary` endpoint (totals, active users, period-over-period deltas) — depends on Task 1
- [ ] 3. Implement `GET /api/analytics/timeseries` endpoint with date-range and granularity query params (Zod validated) — depends on Task 1
- [ ] 4. Build dashboard page shell and routing (`/dashboard/analytics`) with layout, date-range picker, and loading/empty states
- [ ] 5. Build summary stat cards component wired to the summary endpoint via TanStack Query — depends on Tasks 2 and 4
- [ ] 6. Build time-series chart component (events and active users over time) wired to the timeseries endpoint — depends on Tasks 3 and 4
- [ ] 7. Write tests: API integration tests for both endpoints and component tests for the stat cards and chart — depends on Tasks 5 and 6
- [ ] 8. Write feature documentation: endpoint reference and a short admin guide for the dashboard — depends on Tasks 5 and 6

## Notes

- Schema/API work (Tasks 1-3) and the frontend shell (Task 4) can proceed in parallel
- Charts should follow the existing design-system tokens
- Rollup job for the daily table is out of scope for this phase
