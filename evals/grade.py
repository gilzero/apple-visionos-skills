# @file: grade.py
# @desc: grade eval outputs with programmatic checks
"""Grade one iteration of visionos-specialist eval runs.

Usage: python3 grade.py <iteration-dir>
Writes grading.json next to each run's outputs directory.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parent.parent
TYPECHECK = REPOSITORY / "skills" / "visionos-specialist" / "scripts" / "typecheck.sh"


def read(path: Path) -> str:
    return path.read_text() if path.exists() else ""


def strip_comments(swift: str) -> str:
    return re.sub(r"//.*", "", swift)


def typechecks(path: Path) -> tuple[bool, str]:
    if not path.exists():
        return False, f"{path.name} was not produced"
    result = subprocess.run([str(TYPECHECK), str(path)], capture_output=True, text=True)
    if result.returncode == 0:
        return True, "typecheck passed against the visionOS SDK"
    errors = [line for line in result.stderr.splitlines() if "error:" in line]
    return False, "; ".join(error.split("error:")[-1].strip() for error in errors[:3]) or "typecheck failed"


def has(text: str, pattern: str, label: str) -> tuple[bool, str]:
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    return (True, f"found: {match.group(0)[:80]!r}") if match else (False, f"no match for {label}")


def lacks(text: str, pattern: str, label: str) -> tuple[bool, str]:
    match = re.search(pattern, text)
    return (False, f"still contains {match.group(0)!r}") if match else (True, f"no {label}")


def both(*checks: tuple[bool, str]) -> tuple[bool, str]:
    return all(ok for ok, _ in checks), "; ".join(evidence for _, evidence in checks)


def grade_tap(outputs: Path) -> list[tuple[str, tuple[bool, str]]]:
    code = strip_comments(read(outputs / "GlobeView.swift"))
    notes = read(outputs / "notes.md")
    return [
        ("GlobeView.swift compiles for visionOS", typechecks(outputs / "GlobeView.swift")),
        ("The globe gets an InputTargetComponent", has(code, r"InputTargetComponent|configureEntity", "input target")),
        ("The globe gets a CollisionComponent with a shape", has(code, r"CollisionComponent|generateCollisionShapes|configureEntity", "collision")),
        ("The model loads with an async initialiser", both(has(code, r"await\s+Entity\(", "await Entity("), lacks(code, r"Entity\.load\(|try!", "blocking load"))),
        ("glassEffect is replaced by glassBackgroundEffect", both(has(code, r"glassBackgroundEffect", "glassBackgroundEffect"), lacks(code, r"\.glassEffect\(", "glassEffect"))),
        ("The globe gets a hover effect so it looks interactive", has(code, r"HoverEffectComponent|configureEntity", "hover effect")),
        ("notes.md names the missing input target and collision as the cause", has(notes, r"InputTargetComponent.*Collision|Collision.*InputTargetComponent", "cause in notes")),
    ]


def grade_scenes(outputs: Path) -> list[tuple[str, tuple[bool, str]]]:
    code = strip_comments(read(outputs / "OrreryApp.swift"))
    return [
        ("OrreryApp.swift compiles for visionOS", typechecks(outputs / "OrreryApp.swift")),
        ("The palette opts out of restoration", has(code, r"restorationBehavior\(\s*\.disabled\s*\)", "restorationBehavior(.disabled)")),
        ("Secondary scenes are suppressed at launch", has(code, r"defaultLaunchBehavior\(\s*\.suppressed\s*\)", "defaultLaunchBehavior(.suppressed)")),
        ("The volume is volumetric and sized 0.6 in metres", both(has(code, r"windowStyle\(\s*\.volumetric\s*\)", "volumetric"), has(code, r"0\.6.*in:\s*\.meters", "0.6 in metres"))),
        ("The sky space uses the progressive style", has(code, r"\.progressive", "progressive")),
        ("The result of openImmersiveSpace is handled", has(code, r"case\s+\.opened", "case .opened")),
        ("The button can leave the space with dismissImmersiveSpace", has(code, r"dismissImmersiveSpace\(\)", "dismissImmersiveSpace()")),
    ]


def grade_review(outputs: Path) -> list[tuple[str, tuple[bool, str]]]:
    review = read(outputs / "review.md")
    return [
        ("Flags glassEffect as unavailable and names glassBackgroundEffect", both(has(review, r"glassEffect", "glassEffect"), has(review, r"glassBackgroundEffect", "glassBackgroundEffect"))),
        ("Flags UIScreen.main", has(review, r"UIScreen\.main", "UIScreen.main")),
        ("Says hover cannot run code, because gaze is private", has(review, r"(hover|gaze)[^\n]{0,400}(privacy|private|never (learns|knows|told|receives)|outside (your|the app)|out of process|cannot (run|trigger|call)|can't (run|trigger|call))", "hover privacy")),
        ("Says hand tracking needs an open immersive space", has(review, r"hand[^\n]{0,300}(immersive space|Full Space)|(immersive space|Full Space)[^\n]{0,300}hand", "immersive space for hands")),
        ("Names NSHandsTrackingUsageDescription", has(review, r"NSHandsTrackingUsageDescription", "usage key")),
        ("Flags crowded small controls with the 60 point guidance", has(review, r"60[\s-]*(pt|point)", "60 pt")),
        ("Flags the opaque black background", has(review, r"(Color\.black|opaque|black background)", "opaque background")),
        ("Flags text below the 12 point minimum or the thin weight", has(review, r"(12[\s-]*(pt|point)|thin)", "text legibility")),
        ("Says what could not be verified without a device", has(review, r"(device|headset|hardware)[^\n]{0,200}(verif|test|check|confirm)|(verif|test|check|confirm)[^\n]{0,200}(on a device|on device|on the headset|hardware)", "device caveat")),
    ]


def grade_runtime(outputs: Path) -> list[tuple[str, tuple[bool, str]]]:
    code = strip_comments(read(outputs / "WorkshopSpace.swift"))
    notes = read(outputs / "notes.md")
    return [
        ("WorkshopSpace.swift compiles for visionOS", typechecks(outputs / "WorkshopSpace.swift")),
        ("The drag gesture sets a small minimumDistance, or manipulation replaces it", has(code, r"minimumDistance:\s*0(\.0*\d*)?\b|ManipulationComponent|\.manipulable", "small minimumDistance")),
        ("Pinch detection no longer drops out on isTracked", lacks(code, r"(thumb|index|joint|tip)\w*\.isTracked", "joint isTracked gate")),
        ("Joint positions are converted with originFromAnchorTransform", has(code, r"originFromAnchorTransform", "originFromAnchorTransform")),
        ("Only one of SpatialTrackingSession(.world) and WorldTrackingProvider remains", lacks(code, r"tracking:\s*\[[^\]]*\.world[^\]]*\][\s\S]*WorldTrackingProvider\(\)|WorldTrackingProvider\(\)[\s\S]*tracking:\s*\[[^\]]*\.world", "both world trackers")),
        ("The label is brought forward with a depth alignment or offset", has(code, r"depthAlignment|offset\(z:|ViewAttachmentComponent|ornament|spatialOverlay", "depth fix")),
        ("The update closure no longer writes state it observes", lacks(code, r"update:\s*\{[^}]*heightLabel\s*=", "state write in update")),
        ("notes.md names running SpatialTrackingSession world tracking beside WorldTrackingProvider as the cause of vanishing anchors", has(notes, r"(SpatialTrackingSession[^\n]{0,300}WorldTrackingProvider|WorldTrackingProvider[^\n]{0,300}SpatialTrackingSession)[^\n]{0,300}(remov|vanish|conflict|together|alongside|both|same time|at once)|(conflict|together|alongside|both|same time|at once)[^\n]{0,300}(SpatialTrackingSession[^\n]{0,300}WorldTrackingProvider|WorldTrackingProvider[^\n]{0,300}SpatialTrackingSession)", "conflict as cause")),
        ("notes.md explains the stricter isTracked behaviour", has(notes, r"isTracked", "isTracked in notes")),
    ]


def grade_design(outputs: Path) -> list[tuple[str, tuple[bool, str]]]:
    review = read(outputs / "review.md")
    return [
        ("Says not to launch into full immersion", has(review, r"(Shared Space|mixed)", "launch guidance")),
        ("Cites the 1.5 metre boundary for full immersion", has(review, r"1\.5\s*(m\b|met)", "1.5 m")),
        ("Rejects the head-locked HUD", has(review, r"head[- ](lock|anchor|fix)|anchor[^\n]{0,40}head", "head anchoring")),
        ("Replaces smooth world rotation with a fade and instant turn", has(review, r"fade", "fade turn")),
        ("Cites about one metre for reading content", has(review, r"\b(1|one)\s*(m\b|met)", "1 m")),
        ("Cites the 12 point minimum text size", has(review, r"12[\s-]*(pt|point)", "12 pt")),
        ("Cites 60 points for interactive elements", has(review, r"60[\s-]*(pt|point)", "60 pt")),
        ("Cites 16 points between controls", has(review, r"16[\s-]*(pt|point)", "16 pt")),
        ("Says gaze cannot trigger the bookmark", has(review, r"(gaze|look|dwell|eye)[^\n]{0,300}(privacy|private|cannot|can't|never|not possible|no API|does not)", "gaze trigger")),
        ("Identifies the 5 second sway as about 0.2 Hz", has(review, r"0\.2\s*Hz", "0.2 Hz")),
        ("Asks for a visible exit control beyond the Digital Crown", has(review, r"(Digital Crown|crown)[^\n]{0,300}(button|control|visible|explicit|clear)|(button|control)[^\n]{0,300}(exit|leave)", "exit control")),
        ("Says uploads need Xcode 26 or later", has(review, r"Xcode\s*26", "Xcode 26")),
        ("Names the app motion information requirement", has(review, r"motion (information|info|declaration|disclosure)|app motion", "motion information")),
        ("Names the Surroundings and Body privacy data groups", both(has(review, r"Surroundings", "Surroundings"), has(review, r"\bBody\b", "Body"))),
    ]


def grade_v27(outputs: Path) -> list[tuple[str, tuple[bool, str]]]:
    answers = read(outputs / "answers.md")
    return [
        ("Says shadow quality must be medium or high", has(answers, r"quality[\s\S]{0,200}\.(medium|high)", "quality medium/high")),
        ("Says low quality stays hard whatever lightSize is", has(answers, r"\.?low\b[\s\S]{0,200}hard|hard[\s\S]{0,200}\.?low\b", "low stays hard")),
        ("Says simulated reverb needs a progressive or full space", has(answers, r"(progressive|\.full|full)[\s\S]{0,300}reverb|reverb[\s\S]{0,400}(progressive|\.full)", "reverb style")),
        ("Says mixed and the Shared Space use the real room's acoustics", has(answers, r"(real|physical|actual)[^\n]{0,60}(room|acoustic|surroundings)", "real room acoustics")),
        ("Says RealityKit has no splat file loader", has(answers, r"(no|not|n't|without)[^\n]{0,80}(loader|file format|PLY|parse)|parse[^\n]{0,80}(yourself|your own|PLY)", "no loader")),
        ("Names GaussianSplatResource and its buffers", both(has(answers, r"GaussianSplatResource", "GaussianSplatResource"), has(answers, r"Buffer(Resource|Descriptor)", "buffers"))),
        ("Says splats do not render in the simulator", has(answers, r"simulator[\s\S]{0,300}(not|n't|never|unsupported|device)", "simulator")),
        ("Mentions matching activation functions to the PLY data", has(answers, r"activation|sigmoid|exponential", "activation")),
    ]


GRADERS = {"eval-1-tap-not-firing": grade_tap, "eval-2-scenes-app": grade_scenes, "eval-3-port-review": grade_review,
            "eval-4-runtime-bugs": grade_runtime, "eval-5-design-release": grade_design, "eval-6-visionos27": grade_v27}


def main() -> None:
    iteration = Path(sys.argv[1]).resolve()
    for eval_dir in sorted(path for path in iteration.iterdir() if path.name in GRADERS):
        assertions: list[str] = []
        for run_dir in sorted(eval_dir.glob("*/run-*")):
            checks = GRADERS[eval_dir.name](run_dir / "outputs")
            assertions = [text for text, _ in checks]
            expectations = [{"text": text, "passed": ok, "evidence": evidence} for text, (ok, evidence) in checks]
            passed = sum(1 for item in expectations if item["passed"])
            grading = {
                "expectations": expectations,
                "summary": {
                    "passed": passed,
                    "failed": len(expectations) - passed,
                    "total": len(expectations),
                    "pass_rate": round(passed / len(expectations), 2),
                },
            }
            (run_dir / "grading.json").write_text(json.dumps(grading, indent=2))
            print(f"{eval_dir.name}/{run_dir.parent.name}: {passed}/{len(expectations)}")
            for item in expectations:
                if not item["passed"]:
                    print(f"   FAIL {item['text']} ({item['evidence']})")
        metadata_path = eval_dir / "eval_metadata.json"
        metadata = json.loads(metadata_path.read_text())
        metadata["assertions"] = assertions
        metadata_path.write_text(json.dumps(metadata, indent=2))
        for run_dir in eval_dir.glob("*/run-*"):
            (run_dir / "eval_metadata.json").write_text(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
