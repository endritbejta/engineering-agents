# Engineering Agents

A Claude Code plugin marketplace: Markdown agents and skills, shell and PowerShell scripts, Python tests.

## Commands
- `claude plugin validate . --strict` - validate the marketplace
- `claude plugin validate ./plugins/engineering-team --strict` - validate the plugin
- `python3 tests/hooks/run.py sh -c` - hook tests, free
- `python3 tests/checkpoint.py sh` - checkpoint tests, free
- `tests/launchers.sh` - launcher tests, free; skips `team.ps1` without `pwsh`
- `python3 tests/permissions/run.py` - which commands the rules in `docs/permissions.md` allow, free
- `./scripts/install.sh status` - installed plugin version
- `python3 evals/run.py` - behavior evals (not verified: uses your Claude account, about $14 for the full set)

## Conventions
- Keep each `.sh` and `.ps1` pair equivalent: scripts, checkpoint and hook.
- One rule, one place: a rule for several agents goes in `engineering-standards`, not in an agent.
- Agent `model` fields use aliases (`opus`, `sonnet`, `haiku`), never full IDs.
- Releases bump `version` in `plugin.json` only (not `marketplace.json`), add a `CHANGELOG.md` entry and update `docs/ROADMAP.md`. Full steps: `CONTRIBUTING.md`.

## Known issues
- The installed plugin comes from GitHub, so edits in this clone don't change the running team. To try them, follow "Releasing" in `CONTRIBUTING.md` (throwaway `CLAUDE_CONFIG_DIR`).
