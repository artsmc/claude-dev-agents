# Task List — Notification Preferences (weak-spec-standard fixture)

**Tier:** Standard · companion to `FRD.md`, `TR.md`

## Phase 1: Data & API

- [ ] Create the `notification_preferences` table via migration, with `user_id`, `email_enabled`,
  `sms_enabled`, `muted_until` columns and a foreign key to `users`. (Depends on: none)
- [ ] Implement `GET /api/notification-preferences` and `PUT /api/notification-preferences`
  matching the contract in TR.md, including the 422 validation error for an invalid phone number.
  (Depends on: notification_preferences migration)

## Phase 2: Delivery

- [ ] Wire the email delivery path to the existing mailer service, honoring `email_enabled` and
  `muted_until`, with the retry-then-fallback behavior described in TR.md Error Handling.
  (Depends on: API endpoints)
- [ ] Wire the SMS delivery path to the existing SMS provider, honoring `sms_enabled` and
  `muted_until`. (Depends on: API endpoints)
