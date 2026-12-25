---
name: code-quality
description: Code quality rules for writing, changing and reviewing code, including how to review and report findings and when to add a dependency.
user-invocable: false
---

# Code quality

## Writing code

- Match the surrounding code: style, naming, structure, idioms, libraries.
  Use the repository's formatter and linter; do not hand-format against them.
- Names describe intent. Functions do one thing at one level of abstraction.
- Keep functions and modules small enough to understand without scrolling
  through unrelated concerns, but do not split code just to hit a line count.
- Comments explain *why*, not *what*. Remove commented-out code.
- No dead code, unused parameters, unused dependencies or leftover debug output.

## Dependencies

- Prefer the standard library and existing dependencies. Add a new dependency
  only when it clearly beats writing and owning the code, and check its
  maintenance, licence, size and security record first.
- Use the repository's package manager and keep the lockfile in the change.
- Upgrade dependencies in their own change, reading the changelog for
  breaking changes; never mix a major upgrade into feature work.

## Error handling

- Handle errors at the level that can do something useful with them. Do not
  swallow errors; do not catch just to re-throw unchanged.
- Fail fast on programmer errors and invalid state; recover gracefully from
  expected operational failures (network, timeouts, missing data).
- Error messages say what failed and with what context, without leaking
  secrets or personal data.
- Validate input at trust boundaries; inside the boundary, trust typed data.

## Logging and observability

- Use the repository's logger and log levels. Log what an operator needs to
  diagnose a failure, with context, and never secrets or personal data.

Testing and regression prevention: see the `testing` skill.

## Reviewing code

Review in this order and report findings ranked by severity:

1. Correctness: does it do what was asked, including edge cases and failure paths?
2. Security: does it follow the security baseline?
3. Regressions: what else calls or depends on the changed code?
4. Tests: is the new behavior tested, and do the tests prove it?
5. Maintainability: is it as simple as it can be, consistent with the codebase?
6. Performance: only with a concrete concern or measurement.

Each finding states the location, the problem, a concrete failing scenario,
and a suggested fix. Separate blocking issues from suggestions. Do not pad a
review with style nits the formatter would catch.
