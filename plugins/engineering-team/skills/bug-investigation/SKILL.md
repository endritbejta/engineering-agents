---
name: bug-investigation
description: Systematic procedure for investigating and fixing a bug - reproduce, isolate the root cause, fix with a regression test, verify. Use when something is broken, failing, erroring or behaving unexpectedly.
argument-hint: "<bug description, error or failing test>"
---

# Bug investigation

Reported problem: $ARGUMENTS

Follow the engineering-standards skill; roles and delegation rules are in
the team skill.

## 1. Gather facts

Collect the exact symptom: error messages, stack traces, logs, failing test
output, steps to reproduce, environment, and when it started. Check recent
changes to the affected area (`git log`, related commits).

Classify the tier (team skill) once the scope is clear; it decides the
review in step 5.

## 2. Reproduce

Reproduce the bug locally, ideally as a failing automated test. If it cannot
be reproduced, report what was tried and what information would help, and
stop before guessing at a fix.

## 3. Isolate the root cause

- Form hypotheses and test each one with evidence (logging, a debugger,
  bisecting, narrowing the input). Discard hypotheses the evidence rejects.
- Independent hypotheses can be checked in parallel by `explorer` agents;
  escalate their model or effort for subtle data-flow or concurrency questions.
- Find the cause, not the first place the symptom shows. Ask why it was
  possible, and whether the same flaw exists elsewhere.

## 4. Fix

- Make the minimal fix at the root cause and keep the reproduction as a
  regression test.
- If an attempt fails, follow "When a task fails" in recovery.md.
- If the right fix is large, risky or architectural, present the options
  and a recommendation instead of applying a large change silently.

## 5. Verify

Run the regression test (now passing), the surrounding suite, and linters or
type checks. Confirm the original reproduction no longer fails and the diff
contains nothing outside scope. Get an independent `code-reviewer` review
when the fix is Medium or larger, or security-relevant.

## 6. Report

Use the completion report in the team skill. Include the root cause, why it was
possible, the evidence the fix works, and other places with the same flaw.
