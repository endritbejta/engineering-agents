# Code quality

## Writing code

- Match the surrounding code: style, naming, structure, idioms, libraries.
  Use the repository's formatter and linter; do not hand-format against them.
- Names describe intent. Functions do one thing at one level of abstraction.
- Keep functions and modules small enough to understand without scrolling
  through unrelated concerns, but do not split code just to hit a line count.
- Comments explain *why*, not *what*. Remove commented-out code.
- No dead code, unused parameters, unused dependencies or leftover debug output.
- Prefer the standard library and existing dependencies. Add a new dependency
  only when it clearly beats writing and owning the code, and check its
  maintenance, licence and security record first.

## Error handling

- Handle errors at the level that can do something useful with them. Do not
  swallow errors; do not catch just to re-throw unchanged.
- Fail fast on programmer errors and invalid state; recover gracefully from
  expected operational failures (network, timeouts, missing data).
- Error messages say what failed and with what context, without leaking
  secrets or personal data.
- Validate input at trust boundaries; inside the boundary, trust typed data.

## Testing

- Every behavior change comes with a test that fails without the change,
  unless the repository has no test setup for that area. Then say so in the
  report.
- Bug fixes start with a test that reproduces the bug.
- Test behavior through public interfaces, not implementation details.
- Follow the repository's test layout, framework and naming.
- Run the relevant tests, and the linters and type checkers the repository
  uses, before reporting completion. Never skip, delete or weaken a test to
  get a green result.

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

## Commits

- One logical change per commit, with a message that explains why.
- Never commit secrets, credentials, generated artifacts or local config that
  the repository ignores.
- Follow the repository's branch and commit message conventions.
