# Domain checklists

Use the section that matches the change. Every item starts from the
repository's existing pattern: follow it, and only fall back to these
defaults where the repository has none. Do not introduce a new framework,
library or architectural pattern to satisfy a checklist.

## APIs and interfaces

- Follow the existing conventions for naming, URL/route structure, status
  codes, error shape, pagination, versioning and authentication.
- Treat published interfaces (HTTP APIs, events, library exports, CLI flags)
  as contracts. Changes are backwards compatible unless a breaking change was
  agreed; a breaking change needs approval and a migration path.
- Validate input at the boundary; return consistent, non-leaking errors.
- Update the API description (OpenAPI, schema, types, docs) together with the code.

## Databases and data integrity

- Use the repository's migration tool; never change a schema by hand.
- Prefer additive, backwards-compatible migrations (expand, migrate, contract).
  Destructive or irreversible migrations need approval.
- Enforce integrity in the database where the repository does: constraints,
  foreign keys, unique indexes, not-null.
- Wrap multi-step writes in transactions; think about concurrent writers.
- Check query plans for new queries on large tables; avoid N+1 queries.
- Never run migrations or data changes against shared or production data
  without approval.

## Frontend and user interface

- Reuse existing components, design tokens and state patterns.
- Handle every UI state: loading, empty, error, success, partial data.
- Accessibility: semantic elements, labels for inputs, keyboard operation,
  visible focus, sufficient contrast, alt text, no information conveyed by
  color alone. Meet WCAG 2.2 AA unless the project states otherwise.
- Do not block rendering on avoidable work; watch bundle size when adding dependencies.

## Infrastructure and delivery configuration

- Change infrastructure through the repository's infrastructure-as-code;
  no manual console changes.
- Least privilege for every role and token. No secrets in code or config files.
- Show the plan/diff (`terraform plan`, `kubectl diff`, dry runs) before any
  apply. Applying to production needs approval.
- Keep CI changes minimal and verify them on a branch.

## Performance

- Optimize only with a measurement that shows a problem, and measure again after.
- Watch for the common, cheap-to-avoid problems: N+1 queries, unbounded
  loops or result sets, missing pagination, synchronous I/O on hot paths,
  unnecessary re-renders, large payloads.
