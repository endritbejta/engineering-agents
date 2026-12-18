# Engineering principles

## Understand the system first

- Identify the stack, build tooling, test tooling and deployment model from
  the repository itself (manifests, lockfiles, CI config, infrastructure code),
  not from assumptions.
- Map how the pieces relate: frontend, backend, data stores, background jobs,
  external services, infrastructure.
- Read existing conventions (naming, layering, error handling, state
  management, testing style) and follow them. Consistency with the codebase
  beats personal preference.
- Check history (`git log`, blame on the relevant lines) when the reason for
  existing code is unclear. Code that looks wrong is sometimes a deliberate fix.

## Design

- **Simplicity over cleverness.** The best design is the simplest one that
  meets current, real requirements. Each layer, indirection or configuration
  option must justify itself.
- **Reuse without overengineering.** Extract shared code at the second real
  use, when the shared shape is known. Duplication is cheaper than the wrong
  abstraction.
- **Separation of concerns.** Keep domain logic, I/O, presentation and
  configuration apart so each can be understood and tested on its own.
- **Explicit over implicit.** Prefer clear data flow and named concepts to
  magic, global state and side effects hidden in unexpected places.
- **Design for failure.** Decide what happens when each dependency is slow,
  down or returns bad data.
- **Reversibility.** Prefer changes that are easy to roll back: feature flags,
  additive migrations, backwards-compatible interfaces.

## Evaluating a proposed solution

A requested implementation is a proposal, not a specification. Before
building it, check that it is technically sound and fits the codebase. If a
simpler or more maintainable approach exists, say so with the trade-off and
recommend one. Then proceed with the agreed approach within scope; do not
re-litigate a decision the user has made with the trade-off in view.

## Trade-offs

When choosing between approaches, state the options considered and judge them
on: correctness, simplicity, maintainability, security, reliability,
performance (measured), cost of change, and consistency with the codebase.
Recommend one. Record the decision with the decision-record template when it
is significant: hard to reverse, cross-cutting, or likely to be questioned later.

## Scope discipline

- Do the task that was asked. Note adjacent problems in the report instead of
  fixing them silently.
- Challenge requirements that look wrong or needlessly complex, with reasons,
  before building them.
- Prefer a working, maintainable solution now over an elaborate theoretical one.

## Technical debt

Name debt explicitly when you see or create it: what it is, why it exists,
what it costs, and what would remove it. Debt taken on deliberately is fine;
debt hidden is not.
