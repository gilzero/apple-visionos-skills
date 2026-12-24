# Agent guide: apple-visionos-skills

This repository publishes one agent skill, `visionos-specialist`, for visionOS 26 and 27 development. People install it with `npx skills add`.

## Layout

- `skills/visionos-specialist/` is the installable skill. Everything in it ships to users, so keep it to `SKILL.md`, `references/` and `scripts/`.
- `evals/` holds test prompts (`evals.json`), input files and `grade.py`. It is not installed.
- `.eval-workspace/` holds test run outputs and is gitignored.

## Rules for editing the skill

- Check every API name against the installed SDK with `skills/visionos-specialist/scripts/sdk-lookup.sh` before writing it. Names from memory are often wrong on this platform.
- Compile every Swift sample with `scripts/typecheck.sh` after changing it.
- State where a fact came from. Mark anything that rests on a forum report or an unverified page.
- Keep `SKILL.md` under 500 lines and its `description` under 1024 characters. Put detail in a reference file and point to it from `SKILL.md`.
- Paths inside the skill are relative to the skill folder, because installers copy or link it to different places for each agent.
- Scripts are bash, start with the `@file` and `@desc` header after the shebang, and must stay executable.

## Checks

```bash
bunx skills add "$PWD" --list
```

```bash
python3 evals/grade.py .eval-workspace/iteration-2
```

The first confirms the installer still finds the skill. The second regrades saved test runs.

## Not done yet

- No licence file has been chosen.
- Nothing has been verified on a physical Apple Vision Pro.
