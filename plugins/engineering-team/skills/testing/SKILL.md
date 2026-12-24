---
name: testing
description: Testing and regression prevention - what to check before changing behavior, how to write tests, what to run afterwards and how to report it.
user-invocable: false
---

# Testing and regression prevention

## Before changing code

- Identify the behavior that must stay the same: callers, consumers, public
  APIs, data contracts, events, configuration, UI flows.
- Find what depends on the code you change (search for usages, imports,
  routes, schema references) and note the modules that could be affected.
- Find the existing tests that cover the area and run them first, so you
  know the baseline. Note pre-existing failures; do not hide them.
- Prefer the smallest change that achieves the goal over refactoring.

## Writing tests

- Every behavior change comes with a test that fails without the change,
  unless the repository has no test setup for that area. Then say so.
- Bug fixes start with a test that reproduces the bug; keep it as a regression test.
- Test behavior through public interfaces, not implementation details.
- Cover the failure paths and edge cases that matter, not only the happy path.
- Follow the repository's test framework, layout, naming and fixtures.
- Tests are deterministic: no reliance on wall-clock time, ordering,
  network or shared state without control.

## After changing code

- Run the tests for the changed area and for the dependents you identified;
  run the full suite when the change is cross-cutting and the suite is affordable.
- Run the repository's linters, type checkers and build.
- Review your own diff (`git diff`) for changes outside the requested scope
  and revert them.
- Never skip, delete, weaken or mark flaky a test to get a green result. If a
  test is wrong, fix it and explain why.

## Reporting

Report the exact commands run and their results. "Tests pass" without a
command and a count is not evidence.
