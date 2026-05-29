# Agent Skills

Personal, cross-agent skills managed as the canonical source of truth.

## Layout

Each skill lives in its own folder and should include a `SKILL.md` file:

```text
skill-name/
  SKILL.md
  scripts/
  references/
  templates/
```

Only `SKILL.md` is required. Supporting folders are optional and should be added only when the skill needs executable helpers, reference material, or reusable templates.

## Local Usage

This repository is intended to be the master skills directory:

```text
/Users/hyerimjeong/.agents/skills
```

Tool-specific skill directories should point back here with symlinks so Codex, Claude Code, and other agents use the same source instead of drifting into separate copies.

## Safety

Do not commit secrets, account credentials, API keys, local cache files, exported chat logs, or private user data. If a skill needs credentials, document the required environment variables and keep real values outside this repository.

## Conventions

1. Keep each skill focused on one repeatable workflow.
2. Put the trigger conditions in the `description` field.
3. Prefer small helper scripts over long pasted command sequences.
4. Keep examples generic unless a private workflow explicitly requires local context.
5. Review `scripts/` before installing or sharing third-party skills.
