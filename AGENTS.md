# Repository guidelines

This repository is a library of agent skills. Each skill is `skills/<name>/SKILL.md` plus optional `scripts/`, `references/` and `assets/`, and the directory name equals the skill's `name`. Installation and usage are described for people in [README.md](README.md).

## Layout

- `skills/`: the skills. Users install this directory through the plugin marketplace, `pi install`, or by copying it, so everything in it ships.
- `.claude-plugin/marketplace.json`: groups the skills into Claude Code plugins. `package.json` makes the repository a pi package that takes every skill in `skills/`.
- `instructions/instructions.md`: global defaults that users import into their user-level `CLAUDE.md` or `AGENTS.md`, so they load in every session. It is written for agents, in English. Keep it short: every session pays for it. Keep `SKILL.md` files out of `instructions/`, and do not name a file there `AGENTS.md`, `CLAUDE.md` or `GEMINI.md`, so that no tool loads it as a skill or as this directory's rules.
- `science-coding/`: a standing-rule template (`AGENTS.md`) that users copy into a scientific project, and its README. It is not a skill, and its rules do not govern work in this repository.
- `tests/`: the checks under "Checks". `evals/`: trigger evals for `claude plugin eval`, described in [evals/README.md](evals/README.md).
- `docs/`: usage of `delegated-work` and `multi-model-review` for people, and `verification-status.md`, which lists the flows that were run for real and those that were not. Update that list when you change or test a flow. `docs/archive/` holds old plans and reviews that name files and flows since removed: do not update it or take it as current.

## Language

- Write text that agents read in English: `SKILL.md`, `references/`, agent definitions, `instructions/`, script comments, and this file.
- Write documents for people in Simplified Chinese: `README.md`, `docs/`, `evals/README.md` and `science-coding/README.md`.

## Writing skills

- `description` is loaded into every session. Keep it to when the skill applies.
- Keep `SKILL.md` to what every use of the skill needs. Move material that only some uses need into `references/`, and say in `SKILL.md` when to read each file.
- Refer to another section by its quoted heading, never by its number.
- Scripts run with the system `python3` or `bash` and use only the standard library: a skill installed by copying has no environment to install packages into.

## Files kept in sync

Several texts exist in two places so that each skill can be installed alone. Change both sides together.

| Text | Copies | Checked by |
| :--- | :--- | :--- |
| Subagent `description` and body | `skills/delegated-work/agents/*.md` and the same file in `agents-opencode/` | `tests/delegated-work-sync.sh` |
| Subagent file list | `skills/delegated-work/agents/` and the `agents` list in `marketplace.json` | `tests/delegated-work-sync.sh` |
| Worker rules | `skills/delegated-work/agents/work.md` and the block in `skills/right-sized-work/references/portable.md` | `tests/delegated-work-sync.sh`, by phrase |
| Right-sized work block | `skills/right-sized-work/references/portable.md` and `instructions/instructions.md`, word for word | `tests/delegated-work-sync.sh` |
| `scripts/hc-wait.py` | `delegated-work` and `multi-model-review`, byte for byte | `tests/multi-model-review-sync.sh` |
| Headings that `delegated-work` cites as `multi-model-review's "<heading>"` | `skills/multi-model-review/SKILL.md` | `tests/multi-model-review-sync.sh` |
| `hc` launch commands, model IDs, blocked agents, requirements | `references/herdr.md` in `delegated-work` and in `multi-model-review`, equal once worker and reviewer wording is evened out | `tests/multi-model-review-sync.sh` |
| Path of the saved reviewer set | `SKILL.md` of `multi-model-review` and of `delegated-work` | `tests/multi-model-review-sync.sh` |
| What `delegated-work` and `multi-model-review` do and need | The skill files, `docs/delegated-work.md`, `docs/multi-model-review.md`, and the requirements in `README.md` | Nothing: reread those documents |

## Add or remove a skill

- Add the skill to a plugin's `skills` list in `marketplace.json` and to the table in `README.md`. A new plugin also needs its install command in `README.md`.
- A skill that loads only on explicit invocation needs all of: `disable-model-invocation: true` in the frontmatter, `agents/openai.yaml` with `policy.allow_implicit_invocation: false`, a `description` that starts with `Explicit invocation only`, and its name in the explicit-invocation section of `README.md`.
- Users who installed by copying keep files that the repository later removes. When you delete or rename a shipped file, add it to the update notes in `README.md`.

## Checks

Run all of these after any change. The shell scripts print one `ok` or `FAIL` line per check and exit 1 on a failure.

```bash
for t in tests/*.sh; do bash "$t"; done
python3 tests/docs-style-lint.py
```

`.github/workflows/tests.yml` runs the same commands on every push to `master` and on pull requests. The trigger evals start paid model sessions and are not part of these checks; run them as [evals/README.md](evals/README.md) describes when you change how `delegated-work` is invoked.
