# TR — Fixture: Notification Preferences (weak-spec-standard)

**Tier:** Standard · companion to `FRD.md`, `task-list.md`

Technical requirements for the notification-preferences feature described in FRD.md (Feature
Requirement Document).

## API Endpoints

- `GET /api/notification-preferences` — returns the current user's channel settings.
- `PUT /api/notification-preferences` — updates channel settings. Request body:
  `{ email: boolean, sms: boolean, muted_until: string|null }`. Response: the updated
  preferences object.

## Data Model

`notification_preferences` table/schema:

| field | type | notes |
|---|---|---|
| user_id | string | primary key, foreign key to users |
| email_enabled | boolean | default true |
| sms_enabled | boolean | default false |
| muted_until | date | nullable |

Field: `muted_until` accepts an ISO-8601 date or null.

## Error Handling

- Invalid phone number on SMS enable returns a 422 validation error.
- A delivery failure triggers one retry with exponential backoff before falling back silently to
  the next enabled channel; the failure and fallback are logged.
- Request timeout after 5 seconds returns a 504 to the caller.

## Security

- All endpoints require an authenticated session (existing auth middleware); no new authorization
  scope is introduced. Phone numbers are stored using the existing encryption-at-rest policy.
