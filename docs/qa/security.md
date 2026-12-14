# Security review | 12 December 2026

Scope covered this repository, isolated application inputs, local browsers and the approved test database. No security probes were sent to external systems. This is a targeted review, not a penetration test or certification.

## Findings and fixes

- **Registration validation disclosure.** A short synthetic password appeared in the original HTTP 422 response. FastAPI now returns only location, type and message, omitting raw inputs and validator context. The test checks the rejected value is absent from the response and application request log. Registration rejects unexpected fields, including role. The repository already assigned customer server-side.
- **Response protection.** A local request confirmed the original API lacked nosniff. Added nosniff, DENY framing and no-referrer to responses handled by the traffic middleware. Added no-store for authentication, authenticated API calls and writes. Vite dev and preview send nosniff, no-referrer and CSP directives restricting frames, objects and base URLs. Static hosting will need its own response headers. HTTPS and HSTS depend on deployment.
- **Failure behavior.** Controlled failure after product insert returned a generic 500 and no committed product. SQLAlchemy hides parameter values. Request logs use route templates and request IDs, without request bodies, raw paths, query strings, cookies or credentials. Server access logs and uncaught exception tracebacks are separate logging surfaces requiring deployment review.

## Controls checked

| Area | Evidence and residual risk |
|---|---|
| SQL and access control | Reviewed SQLAlchemy predicates, parameter binding, sort order and static migration statements. Product filtering accepts apostrophes. Search wildcard characters may broaden catalogue matches. Customer lookups and cancellations use both customer and order IDs. Cross-account reads and cancellation return 404. Admin APIs require the current database role. |
| Authentication | Verified Argon2id storage and password verification, duplicate registration, incorrect password, invalid token, future issue time, expired and missing expiry claims, malformed subjects and 401 challenges. JWT decoding restricts algorithms to server configuration. Login and registration share a bounded per-address limiter. Limits are per process. Duplicate registration still reveals whether an address exists. |
| XSS and browser storage | Product labels render as React text, including the markup fixture. No HTML injection APIs are used for product data. The storefront accepts local paths and HTTPS images with a referrer policy. Third-party images can still reveal network metadata. Tokens remain in memory. Cart items and pending retry keys persist locally and are visible to other users of that browser profile. In-memory tokens remain accessible to executing page scripts. |
| CSRF and CORS | API authentication uses an explicit bearer header, with no automatic session cookie. Preflight tests allowed the local frontend and rejected an unrelated origin. Test-only CORS adds the isolated preview port. Revisit CSRF protections if cookie authentication is introduced. |
| Secrets | Both backend environment files are ignored and untracked. Only the API base URL belongs in frontend configuration. No credential values are included in these reports. |

Review references include the OWASP [REST security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html), [authorization](https://cheatsheetseries.owasp.org/cheatsheets/Authorization_Cheat_Sheet.html), [password storage](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html), [logging](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html), [SQL injection prevention](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html), [XSS prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html) and [CSRF prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html) cheat sheets.
