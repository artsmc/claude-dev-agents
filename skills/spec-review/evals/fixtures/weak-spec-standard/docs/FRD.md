# FRD — Fixture: Notification Preferences (weak-spec-standard)

**Tier:** Standard · companion to `TR.md`, `task-list.md`

> This is a deliberately-planted-gap fixture for `skills/spec-review/evals/` (Task 16 of
> feature-graph-orchestration). It exists to demonstrate a defect class that the automated
> single-pass critique (`critique_plan.py`) structurally cannot detect, because its acceptance
> criteria check is file-level ("does an Acceptance Criteria heading exist anywhere in this
> file?"), not per-requirement.

## Business Objectives

Let users choose how they are notified about account activity, and prove each notification path
actually fires within a measurable window.

## Target Users

Existing authenticated users configuring their own notification preferences.

## Requirements

FR-1: Users can subscribe to email notifications for account activity.

### Acceptance Criteria

- At least one email is delivered within 60 seconds of the triggering event, verified by the
  integration test harness.
- Unsubscribing stops further email delivery for that event type within one request cycle.

FR-2: Users can subscribe to SMS notifications for account activity.

Users can toggle SMS delivery in their profile settings. When enabled, activity-triggering events
send an SMS to the user's verified phone number.

FR-3: Users can mute all notifications for a rolling window.

A "mute all" control suspends every outbound notification channel for the user for a rolling
24-hour window, after which delivery resumes automatically.

## Success Metrics

- Adoption of at least one notification channel by 60% of active users within the first month.

## Dependencies

- Existing user profile service (phone/email verification already implemented).
