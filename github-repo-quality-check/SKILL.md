---
name: github-repo-quality-check
description: Check GitHub repository quality before recommending, installing, cloning, integrating, or building on a repo. Use when a user provides a GitHub URL or repo name for evaluation, asks whether a repo is good enough, asks to connect or implement from a repo, asks for alternatives, or when popularity, maintenance, trust, GitHub stars, forks, issue activity, community response, release cadence, or adoption risk could materially affect the recommendation.
---

# GitHub Repo Quality Check

## Core Rule

Before treating a GitHub repository as a good source, dependency, template, automation base, or integration target, collect quality signals and tell the user if the repo looks weak, niche, stale, or unproven.

Do this even when the user's first question is about feasibility. Separate:

1. Can this repo technically work?
2. Is this repo a strong choice?
3. Are there stronger alternatives?

## Quick Workflow

1. Resolve the repo from the GitHub URL or `owner/name`.
2. Run `scripts/github_repo_quality.py owner/name --alternatives "<search terms>"` when alternatives matter.
3. Report the key quality signals before implementation work:
   - stars, forks, watchers, open issues
   - created date, pushed date, archived status
   - open issue count, issue comments, commented issue ratio
   - recent commit dates when useful
   - alternative repos with higher stars or stronger community response
4. Use a clear verdict:
   - `Strong candidate`: popular, active, relevant, and community signals are healthy.
   - `Usable but niche`: technically useful, but weak adoption or low discussion.
   - `Risky base`: stale, low adoption, low engagement, unclear maintenance, or better alternatives exist.
5. If the user is about to spend implementation time, explicitly state the tradeoff before proceeding.

## Reporting Format

Keep the report concise:

```markdown
Verdict: Usable but niche.

Why:
- Stars: 769, forks: 109, watchers: 10.
- Recent activity: pushed 2026-05-28.
- Community response: 37 open issues, only 1 total comment on open issues.
- Better candidate found: Thysrael/Horizon has 4,890 stars and 675 forks.

Recommendation:
Use this repo only if its specific workflow matters. Compare with Horizon before building.
```

## Alternative Search Guidance

Search alternatives when:

- stars are under 1,000 for a repo that will become workflow infrastructure
- issue comments are near zero
- repo is user-provided but the user's goal is broader than that repo
- the repo will be connected to local automation, Obsidian, messaging, scheduled jobs, or paid workflows

Use search terms from the domain and delivery mode, for example:

- `AI news daily digest GitHub Actions Telegram`
- `AI newsletter automation RSS GitHub`
- `daily AI digest`
- `Hacker News AI digest`
- `arxiv AI news telegram`

The bundled script filters unrelated `awesome-*` and broad curated-list repositories by default. Use `--include-lists` only when the user explicitly wants curated lists.

## Script

Use:

```bash
python3 /Users/hyerimjeong/.codex/skills/github-repo-quality-check/scripts/github_repo_quality.py owner/name --alternatives "query words"
```

The script uses GitHub's public API and does not require a token for light use. If the API rate limit is hit, fall back to `curl` or browser search and say that rate limiting affected the check.
