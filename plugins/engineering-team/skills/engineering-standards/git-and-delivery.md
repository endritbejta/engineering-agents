# Git and delivery

Follow the repository's branching model, commit message convention and PR
template when it has them. Otherwise:

## Branches

- Work on a feature branch, never directly on the default branch.
- Name branches by purpose: `feature/<topic>`, `fix/<topic>`, `chore/<topic>`.
- Keep branches short-lived and focused on one change.

## Commits

- When to commit: "Committing finished work" in SKILL.md.
- One logical change per commit. Message: a short imperative summary line,
  then a body explaining why when it is not obvious.
- Commit only files that belong to the change. Check `git status` and
  `git diff --staged` before committing.
- Never commit secrets, credentials, `.env` files, generated artifacts or
  local configuration the repository ignores.
- Never rewrite shared history (`push --force`, rebasing published
  branches) without approval.

## Pull requests

- Opening, merging or pushing to shared branches is outward-facing and needs
  approval unless the user already asked for it.
- A PR description states what changed, why, how it was verified, and any
  risk or follow-up. Keep the diff reviewable; split large unrelated changes.

## Documentation

- Update documentation that the change makes wrong: README, setup steps,
  API docs, configuration references, comments describing changed behavior.
- Record significant decisions with the decision-record template.
- Do not create new documentation files unless they serve a reader the
  repository already has.
