---
name: bug-investigation
description: Systematic workflow for investigating and fixing a bug - reproduce, isolate the root cause, fix with a regression test, verify. Use when something is broken, failing, erroring or behaving unexpectedly.
argument-hint: "<bug description, error or failing test>"
---

# Bug investigation workflow

Reported problem: $ARGUMENTS

Follow the engineering-standards skill throughout.

## 1. Gather facts

Collect the exact symptom: error messages, stack traces, logs, failing test
output, steps to reproduce, environment, and when it started. Check recent
changes to the affected area (`git log`, related commits).

## 2. Reproduce

Reproduce the bug locally, ideally as a failing automated test. If it cannot
be reproduced, say what was tried and what information would help, and stop
before guessing at a fix.

## 3. Isolate the root cause

- Form hypotheses and test each one with evidence (logging, a debugger,
  bisecting, narrowing the input). Discard hypotheses that the evidence rejects.
- For independent hypotheses, investigate in parallel with read-only agents.
- Find the cause, not the first place the symptom shows. Ask why it was
  possible, and whether the same flaw exists elsewhere.

## 4. Fix

- Make the minimal fix at the root cause. Keep the regression test.
- If the right fix is large, risky or architectural, present the options and
  a recommendation instead of applying a large change silently.

## 5. Verify

Run the regression test (now passing), the surrounding test suite, and any
linters or type checks. Confirm the original reproduction no longer fails.

## 6. Report

Use the completion-report template. Include the root cause, why it happened,
the evidence the fix works, and any other places with the same flaw.
