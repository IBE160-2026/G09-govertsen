# Deferred Work

- source_spec: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
  summary: Add a handler for FastAPI `RequestValidationError` so invalid form or path input shows the Norwegian error page, not English JSON 422.
  evidence: medium, unverified. No route takes parameters in Story 1.1; first reachable with the form in Story 1.2. Settled by posting invalid input to the first form.
- source_spec: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
  summary: Send `Content-Security-Policy` (`default-src 'self'; frame-ancestors 'none'`) and `X-Frame-Options: DENY` so another site cannot frame PTS (clickjacking).
  evidence: medium, unverified. No state-changing action exists yet; should be in place before the first POST form (Story 1.2).
- source_spec: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
  summary: Extend the AD-1 layer test to web, services, db and excel (web must not import db/excel; db/excel must not import services/web).
  evidence: medium, unverified. Only the domain rule is tested; the other layers are empty packages until later stories.
- source_spec: `.docs/implementation-artifacts/spec-1-1-set-up-the-project.md`
  summary: Test that `PTS_CONFIG` and `demo_today` reach `Clock`, and decide whether `Clock.now()` should follow the demo date.
  evidence: medium, unverified. Nothing reads the clock yet; `now()` ignores `fixed_today`. Settle with the first date-dependent story.
