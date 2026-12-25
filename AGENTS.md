# Repository guidelines

This repository is a library of agent skills. Each skill is `skills/<name>/SKILL.md` plus optional `scripts/`, `references/` and `assets/`, and the directory name equals the skill's `name`. Installation and usage are described for people in [README.md](README.md).

## Layout

- `skills/`: the skills. Users install this directory through the plugin marketplace, `pi install`, or by copying it, so everything in it ships.
- `.claude-plugin/marketplace.json`: publishes every skill as one Claude Code plugin, `shouyu-spellbook`. `package.json` makes the repository a pi package that takes every skill in `skills/`.
- `instructions/instructions.md`: global defaults that users import into their user-level `CLAUDE.md` or `AGENTS.md`, so they load in every session. It is written for agents, in English. Keep it short: every session pays for it. Keep `SKILL.md` files out of `instructions/`, and do not name a file there `AGENTS.md`, `CLAUDE.md` or `GEMINI.md`, so that no tool loads it as a skill or as this directory's rules.
- `science-coding/`: a standing-rule template (`AGENTS.md`) that users copy into a scientific project, and its README. It is not the `science-coding` skill, which is `skills/science-coding/`, and its rules do not govern work in this repository.
- `tests/`: the checks under "Checks"; `tests/local/` holds a check to run by hand, described there. `evals/`: trigger evals for `claude plugin eval`, described in [evals/README.md](evals/README.md).
- `docs/`: usage of `multi-agent-cowork` and `multi-model-review` for people, and `verification-status.md`, which lists the flows that were run for real and those that were not. Update that list when you change or test a flow. `docs/archive/` holds old plans and reviews that name files and flows since removed: do not update it or take it as current.

## Language

- Write text that agents read in English: `SKILL.md`, `references/`, `instructions/`, script comments, and this file.
- Write documents for people in Simplified Chinese: `README.md`, `docs/`, `evals/README.md` and `science-coding/README.md`.

## Writing skills

- `description` is loaded into every session. Keep it to when the skill applies.
- Keep `SKILL.md` to what every use of the skill needs. Move material that only some uses need into `references/`, and say in `SKILL.md` when to read each file.
- Keep each `SKILL.md` within 16,000 bytes, which `tests/skills-layout.py` checks: after a conversation compaction, Claude Code keeps only the first 5,000 tokens of an invoked skill.
- Refer to another section by its quoted heading, never by its number.
- Scripts run with the system `python3` or `bash` and use only the standard library: a skill installed by copying has no environment to install packages into.

## Files kept in sync

Several texts exist in more than one place so that each skill can be installed alone. Change every copy together.

| Text | Copies | Checked by |
| :--- | :--- | :--- |
| `scripts/launch.py`, which holds the launch commands; `scripts/hc-wait.py`; `scripts/tree-state.py`, which records the commit, the staged tree and the working tree; `scripts/harnesses.py`, which fetches and saves the harness list; and `references/settings.md`: the harness list, how to ask for a model, effort and harness, the harness launch policies, the saved reviewer set and the saved roles | `multi-agent-cowork` and `multi-model-review`, byte for byte | `tests/multi-model-review-sync.sh` |
| A section cited by its quoted heading, in the same skill or as `<skill>'s "<heading>"` | The file that holds the heading | `tests/skills-layout.py` |
| How to run `scripts/launch.py`, model IDs, blocked agents, requirements | `references/herdr.md` in `multi-agent-cowork` and in `multi-model-review`, equal once worker and reviewer wording is evened out | `tests/multi-model-review-sync.sh` |
| Each harness's launch policy | `scripts/launch.py`, `references/settings.md` and `references/herdr.md` of both skills, `docs/multi-agent-cowork.md`, `docs/multi-model-review.md`, and the requirements in `README.md` | Nothing: reread those texts |
| The limit on autonomous fix rounds | `SKILL.md` of `multi-model-review` and of `multi-agent-cowork`, the same lines in both | `tests/multi-model-review-sync.sh` |
| The wait limit, kept under the five-minute prompt-cache lifetime | `LIMIT_S` in `scripts/hc-wait.py`, the minutes and seconds in `references/herdr.md` of both skills, and the minutes in `docs/multi-agent-cowork.md` and `docs/multi-model-review.md` | `tests/multi-agent-cowork-hc-wait.sh` for the script; nothing for the texts |
| Science rules: no unrequested test, backup or dump files, stage products, masks, real-slice checks | `science-coding/AGENTS.md`, `skills/science-coding/SKILL.md` with its `references/`, and the worker block in `skills/science-coding/references/multi-agent-cowork.md`, each worded for its reader | Nothing: reread all three |
| What `multi-agent-cowork` and `multi-model-review` do and need | The skill files, `docs/multi-agent-cowork.md`, `docs/multi-model-review.md`, and the requirements in `README.md` | Nothing: reread those documents |

## Add or remove a skill

`tests/skills-layout.py` checks the first two rules on every skill in `skills/`.

- Add the skill to the plugin's `skills` list in `marketplace.json` and to the table in `README.md`.
- A skill that loads only on explicit invocation needs all of: `disable-model-invocation: true` in the frontmatter, `agents/openai.yaml` with `policy.allow_implicit_invocation: false`, a `description` that starts with `Explicit invocation only`, and its name in the explicit-invocation section of `README.md`.
- Users who installed by copying keep files that the repository later removes. When you delete or rename a shipped file, add it to the update notes in `README.md`.

## Checks

Run all of these after any change. The shell scripts and `tests/skills-layout.py` print one `ok` or `FAIL` line per check and exit 1 on a failure; the command exits 1 if any of them failed.

```bash
status=0
for t in tests/*.sh; do bash "$t" || status=1; done
python3 tests/skills-layout.py || status=1
python3 tests/docs-style-lint.py || status=1
[ "$status" = 0 ]
```

`.github/workflows/tests.yml` runs the same commands on every push to `master` and on pull requests. The trigger evals start paid model sessions and are not part of these checks; run them as [evals/README.md](evals/README.md) describes when you change a skill's `description` or how an explicit-invocation skill is invoked.

After you upgrade `hc` or a harness CLI, or change a launch command, also run `python3 tests/local/harness-contract.py`. It checks every option of the commands that `scripts/launch.py` builds against the installed tools' `--help`, and the `hc get --json` fields that `hc-wait.py` reads. It skips a tool that is not installed, starts and removes one hc terminal, and is not part of CI.

No check covers how `scripts/harnesses.py` reads each tool's model listing. After you upgrade a harness CLI or Magpie, run `python3 skills/multi-agent-cowork/scripts/harnesses.py refresh` and confirm that every installed tool except `claude` still shows its models. This replaces the list saved in `$HOME/.cache/multi-model-review/harnesses.json`.
