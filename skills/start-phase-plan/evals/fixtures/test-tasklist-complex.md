# Task List: SSO / SAML Authentication Across Apps

Add enterprise single sign-on (SAML 2.0) spanning the web app, the Express API, and the Mastra service, including session handling, RBAC, and migration of existing password users.

## Tasks

- [ ] 1. Design and migrate auth schema: `identity_providers`, `sso_sessions`, `user_identities` tables plus role/permission tables for RBAC
- [ ] 2. Implement SAML IdP integration service (metadata exchange, AuthnRequest generation, assertion validation, clock-skew handling) — depends on Task 1
- [ ] 3. Implement JIT user provisioning from SAML assertions (attribute mapping, workspace assignment) — depends on Tasks 1 and 2
- [ ] 4. Implement API auth middleware in the Express API: validate SSO session tokens, attach principal, reject expired/invalid sessions — depends on Task 2
- [ ] 5. Propagate the same auth middleware to the Mastra service so workflow endpoints honor SSO sessions — depends on Task 4
- [ ] 6. Build frontend login flow: IdP discovery screen, SP-initiated redirect, SAML callback handling, error states
- [ ] 7. Build frontend session handling: silent renewal, idle timeout warning, single logout (SLO) support — depends on Tasks 4 and 6
- [ ] 8. Implement RBAC enforcement: role checks in API route guards and permission-aware UI gating — depends on Tasks 1 and 4
- [ ] 9. Build admin settings UI for configuring an identity provider (metadata URL upload, attribute mapping, test connection) — depends on Tasks 2 and 6
- [ ] 10. Security review of the full SSO surface: assertion replay, signature stripping, open-redirect on callback, session fixation, RBAC bypass — depends on Tasks 3, 4, 7, and 8
- [ ] 11. Write migration tooling to move existing password-based users onto SSO identities with a fallback window, plus admin/developer documentation for SSO setup and rollout — depends on Tasks 1, 3, and 9
- [ ] 12. Write tests: unit tests for assertion validation, integration tests for login/logout/RBAC flows, E2E test against a stub IdP — depends on Tasks 7 and 8
- [ ] 13. Deploy to staging and production: rollout plan, feature flag, IdP secrets provisioning, monitoring for auth failures — depends on Tasks 10, 11, and 12

## Notes

- Spans three apps: web frontend, Express API, and Mastra service
- Security review (Task 10) must complete before any deployment
- Existing password login must keep working until migration (Task 11) completes
