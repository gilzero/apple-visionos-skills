# Agent guide: apple-visionos-skills

This repository publishes one agent skill, `visionos-specialist`, for native visionOS 27.3 development. People install it with `bunx skills add`.

## Layout

- `skills/visionos-specialist/` is the installable skill. Everything in it ships to users, so keep it to `SKILL.md`, `references/` and `scripts/`.
- `evals/` holds test prompts (`evals.json`), input files, `grade.py` and `test_skill.py`. It is not installed.
- `.eval-workspace/` holds test run outputs and is gitignored.

## Rules for editing the skill

- Target native visionOS 27.3 with Swift 6. Use current APIs directly. Retain runtime checks for hardware, authorization and tracking loss.
- Keep the deployment target in `scripts/sdk.sh`. Use the selected stable Xcode’s `xros` SDK and verify its reported version. When raising the target, check Apple’s release notes, update the baseline in the skill, docs and evaluations, then rebuild every example.
- Check every API name against the installed SDK with `skills/visionos-specialist/scripts/sdk-lookup.sh` before writing it. Names from memory are often wrong on this platform.
- Compile every Swift sample with `scripts/typecheck.sh` after changing it. Keep each reference’s Swift fences compilable together in reading order, including imports.
- State where a fact came from. Mark anything that rests on a forum report or an unverified page.
- Keep `SKILL.md` under 500 lines and its `description` under 1024 characters. Put detail in a reference file and point to it from `SKILL.md`.
- Paths inside the skill are relative to the skill folder, because installers copy or link it to different places for each agent.
- Scripts are bash, start with the `@file` and `@desc` header after the shebang, and must stay executable.

## Checks

```bash
bunx skills add "$PWD" --list
```

```bash
uv run --python 3.12 evals/test_skill.py -v
```

The first check confirms discovery. The second checks the packaged references, compiles samples and tests the SDK helpers and grader.

Regrade a copy of saved runs with `uv run --python 3.12 evals/grade.py .eval-workspace/<run-directory>`. Use matching prompts and fixtures. Update the prompts and assertions together when changing the rubric.

## Not done yet

- Nothing has been verified on a physical Apple Vision Pro.
