# apple-visionos-skills

An agent skill for building, reviewing and porting Apple Vision Pro apps on visionOS 26 and 27. It works with any agent that reads the `SKILL.md` format, including Claude Code, Codex, Google Antigravity, Cursor and Gemini CLI.

## Install

From GitHub:

```bash
npx skills add gilzero/apple-visionos-skills
```

From a local checkout:

```bash
npx skills add /path/to/apple-visionos-skills
```

The installer asks which agents to set up. To skip the prompts:

```bash
npx skills add gilzero/apple-visionos-skills --skill visionos-specialist -a claude-code codex antigravity -y
```

Add `-g` to install for your user account instead of the current project, and `-a '*'` to install for every agent the installer knows. `bunx skills` works the same way.

The installer writes one copy to `.agents/skills/visionos-specialist`, which Codex, Antigravity, Cursor and Gemini CLI read directly, and links it into `.claude/skills` for Claude Code.

## Example prompts

The skill loads by itself when a request touches visionOS, so there is no command to type. Prompts like these use it:

**Build**

- "Scaffold a visionOS 26 app with a main window, a volume for a 3D model and a progressive immersive space, with a button that opens and closes the space."
- "Add a toolbar ornament under this window and give the custom buttons a hover effect."
- "Let people grab, rotate and resize this entity with their hands."

**Debug**

- "My entity in a `RealityView` ignores taps. Find out why and fix it."
- "World anchors disappear right after I add them. What is causing it?"
- "Hand tracking works in the simulator build but returns nothing on device."

**Review and design**

- "Review `WorkoutPanel.swift` before I ship it on Vision Pro. List each problem with its severity."
- "Check this design spec against Apple's visionOS guidelines and give the number each item breaks."

**Port and release**

- "This iPad app runs as a compatible app on Vision Pro. What do I change to make it native?"
- "What does App Store Connect ask for that is specific to visionOS?"

**Check an API**

- "Is `glassEffect` available on visionOS? Check the SDK."
- "Which visionOS version added `ManipulationComponent`, and what does my code need for visionOS 2 users?"

## What the skill contains

| Path | Purpose |
|---|---|
| `skills/visionos-specialist/SKILL.md` | Choosing a window, volume or immersive space, the rules behind most visionOS bugs, and which reference to read |
| `references/scenes.md` | Windows, volumes, immersive spaces, restoration, placement |
| `references/spatial-ui.md` | Ornaments, glass, hover effects, Look to Scroll, 3D layout |
| `references/realitykit.md` | `RealityView`, entities, input, attachments, materials, performance |
| `references/arkit-and-input.md` | Data providers, hand tracking, accessories, permissions |
| `references/design.md` | Apple's spatial design guidance with its numbers |
| `references/porting-and-release.md` | Porting from iOS, simulator limits, App Store submission |
| `references/whats-new.md` | Which API arrived in which visionOS version |
| `references/review-checklist.md` | Ordered checklist and report format for code review |
| `scripts/sdk-lookup.sh` | Find a declaration and its availability in the installed visionOS SDK |
| `scripts/typecheck.sh` | Compile Swift files for visionOS without an Xcode project |

## Requirements

The reference files work anywhere. The two scripts need macOS with Xcode and the visionOS SDK.

## How the content was checked

- API names and signatures were read from the visionOS 27.3 SDK (Xcode 27.3) on 2026-12-24, and every code sample compiles against it.
- Behaviour and design rules come from Apple's documentation, Human Interface Guidelines, release notes and WWDC25 and WWDC26 sessions.
- One claim rests on a developer forum report: that `SpatialTrackingSession` world tracking conflicts with `WorldTrackingProvider`. The reference says so where it appears.
- Nothing was run on a headset.

## Evaluation

`evals/` holds six test tasks, their input files and a grading script. Each task ran once with the skill and once without.

| Round | With skill | Without skill |
|---|---|---|
| Basics: fix dead taps, scaffold an app, review a ported view | 23 of 23 | 23 of 23 |
| Harder: runtime-only bugs, design and release review, visionOS 27 questions | 31 of 31 | 27 of 31 |

To grade a set of runs:

```bash
python3 evals/grade.py .eval-workspace/iteration-2
```

## Updating for a new SDK

1. Run `scripts/sdk-lookup.sh` on the APIs a reference names and correct anything that moved.
2. Recompile the code samples with `scripts/typecheck.sh`.
3. Update the date and SDK version stated in `SKILL.md` and the reference headers.

## Licence

[MIT](LICENSE)
