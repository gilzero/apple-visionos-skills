# apple-visionos-skills

`visionos-specialist` helps coding agents build, debug and review native Apple Vision Pro apps. It targets **visionOS 27.3** with Swift 6 language mode. The examples were verified with the [visionOS 27.3 SDK in Xcode 27.3](https://developer.apple.com/documentation/xcode-release-notes/xcode-27_3-release-notes).

## Install

Install from GitHub with the Skills CLI.

```bash
bunx skills add gilzero/apple-visionos-skills
```

From a local checkout, run `bunx skills add "$PWD"`. To select agents without the interactive installer, use the following command.

```bash
bunx skills add gilzero/apple-visionos-skills --skill visionos-specialist -a claude-code codex antigravity -y
```

Add `-g` for a user-wide installation or `-a '*'` to select all supported agents. The Markdown references work anywhere. The scripts require macOS and a selected stable Xcode with the visionOS 27.3 SDK or newer.

## Example prompts

- “Build a visionOS 27.3 app with a window, a 60 cm volume and a progressive immersive space. Handle cancellation and dismissal.”
- “My scaled model ignores taps in RealityView. Check its collision shapes and local coordinate space.”
- “Track a stylus alongside other apps on Vision Pro. Which permissions and privacy labels do I need if everything stays on-device?”
- “Review my Vision Pro app for comfort, legibility and motion issues before release.”
- “World anchor updates stop when hand tracking starts. Review my ARKit session lifecycle.”
- “Check how the SwiftUI drag container overload differs from moving a RealityKit entity.”

## Contents

The [entry point](skills/visionos-specialist/SKILL.md) routes each task to a focused reference.

| Reference | Topics |
|---|---|
| [Scenes](skills/visionos-specialist/references/scenes.md) | Launch, multi-scene setup, placement, restoration and immersive transitions |
| [Spatial UI](skills/visionos-specialist/references/spatial-ui.md) | Ornaments, glass, hover, scrolling, layout and drag and drop |
| [RealityKit](skills/visionos-specialist/references/realitykit.md) | Input, systems, attachments, materials, acoustics, splats and performance |
| [ARKit and input](skills/visionos-specialist/references/arkit-and-input.md) | Providers, permissions, hand tracking, persistent anchors and accessories |
| [Design](skills/visionos-specialist/references/design.md) | Interaction targets, typography, motion and comfort |
| [Build and release](skills/visionos-specialist/references/build-and-release.md) | Native targets, simulator limits, privacy and App Store submission |
| [Review checklist](skills/visionos-specialist/references/review-checklist.md) | Severity, evidence, impact and fixes |

## Check an API

Run these from the repository root and substitute the Swift files you want to check.

```bash
skills/visionos-specialist/scripts/sdk.sh
skills/visionos-specialist/scripts/sdk-lookup.sh 'var highFrameRateTrackingEnabled'
skills/visionos-specialist/scripts/typecheck.sh /path/to/Feature.swift
```

Lookup prints matching Swift declarations and their enclosing availability annotations. A miss can mean an imported C or Objective-C declaration. Both tools use the selected Xcode's visionOS SDK. The checker keeps the deployment target at 27.3 even with a newer SDK or a different shell setting. It compiles through Swift's intermediate representation to catch actor isolation errors and discards the compiler output.

## Verification

```bash
bunx skills add "$PWD" --list
uv run --python 3.12 evals/test_skill.py -v
```

The tests check discovery metadata, local links, SDK selection, Swift examples and grading rules. Swift blocks in each reference form a file in reading order. Typechecking does not exercise asset loading, hardware, authorization or rendering.

The [six evaluation prompts](evals/evals.json) cover coding, diagnosis, design and release. Run `uv run --python 3.12 evals/grade.py .eval-workspace/<run-directory>` on a copy of a saved evaluation. The grader rewrites grading and assertion metadata in that directory. Compare runs made with the same prompts and rubric. Inspect runtime and review answers manually even when the automated checks pass.

Sources include the installed SDK, Apple documentation, Human Interface Guidelines, release notes and WWDC sessions. Nothing has been verified on a physical Apple Vision Pro.

## Licence

[MIT](LICENSE)
