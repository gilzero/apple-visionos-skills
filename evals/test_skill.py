# @file: test_skill.py
# @desc: Verify the packaged visionOS skill
import json
import os
import re
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from grade import (
    GRADERS,
    TYPECHECK,
    check_answer_code,
    check_provider_set,
    swift_blocks,
)

SKILL = TYPECHECK.parent.parent
LOOKUP = TYPECHECK.with_name("sdk-lookup.sh")
SDK = TYPECHECK.with_name("sdk.sh")
EVALS = Path(__file__).resolve().parent
TARGET = SDK.read_text().split("readonly deployment_target=", 1)[1].splitlines()[0]


class SkillTests(unittest.TestCase):
    def test_entrypoint(self) -> None:
        entry = (SKILL / "SKILL.md").read_text()
        self.assertLess(len(entry.splitlines()), 500)
        description = entry.split("description: ", 1)[1].splitlines()[0]
        self.assertIn(f"visionOS {TARGET}", description)
        self.assertLess(len(description), 1024)
        for path in (SKILL / "references").glob("*.md"):
            self.assertIn(f"({path.relative_to(SKILL)})", entry)
        for doc in [*SKILL.rglob("*.md"), SKILL.parents[1] / "README.md"]:
            for name in re.findall(r"\]\(([^)#]+\.md)\)", doc.read_text()):
                self.assertTrue(
                    (doc.parent / name).is_file(), f"{doc.name} links to missing {name}"
                )

    def test_sdk_selection(self) -> None:
        with TemporaryDirectory() as scratch:
            root = Path(scratch) / "Test SDK"
            frameworks = root / "System/Library/Frameworks"
            frameworks.mkdir(parents=True)
            (frameworks / "arm64-apple-xros.swiftinterface").write_text(
                "public struct Probe {}\n"
            )
            xcrun = Path(scratch) / "xcrun"
            xcrun.write_text("""#!/bin/bash
[[ "$1 $2" == "--sdk xros" ]] || exit 2
case "$3" in
  --show-sdk-version) echo "$VERSION" ;;
  --show-sdk-path) echo "$ROOT" ;;
  swiftc) printf '%s\\n' "$@" ;;
  *) exit 2 ;;
esac
""")
            xcrun.chmod(0o755)
            env = {
                **os.environ,
                "PATH": f"{scratch}:{os.environ['PATH']}",
                "ROOT": str(root),
            }
            major, minor = map(int, TARGET.split("."))
            older = [f"{major - 1}.10", "unknown", ""]
            if minor:
                older.append(f"{major}.{minor - 1}")
            for version in older:
                with self.subTest(version=version):
                    result = subprocess.run(
                        [SDK],
                        env={**env, "VERSION": version},
                        text=True,
                        capture_output=True,
                        check=False,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"visionOS SDK {TARGET} or newer", result.stderr)
            source = Path(scratch) / "Probe.swift"
            source.touch()
            for version in (
                TARGET,
                f"{TARGET}.1",
                f"{major}.{minor + 10}",
                f"{major + 1}.0",
            ):
                with self.subTest(version=version):
                    selected = {**env, "VERSION": version}
                    output = subprocess.check_output(
                        [TYPECHECK, source], env=selected, text=True
                    )
                    self.assertIn(
                        f"visionOS SDK {version}, deployment target {TARGET}", output
                    )
                    self.assertIn(f"-target\narm64-apple-xros{TARGET}\n", output)
                    self.assertIn(f"-sdk\n{root}\n", output)
                    self.assertIn(
                        "struct Probe",
                        subprocess.check_output(
                            [LOOKUP, "struct Probe"], env=selected, text=True
                        ),
                    )

    def test_swift_samples(self) -> None:
        with TemporaryDirectory() as scratch:
            files = []
            for doc in sorted(SKILL.rglob("*.md")):
                text = doc.read_text()
                if "```swift" not in text:
                    continue
                code = swift_blocks(text)
                self.assertTrue(code, f"Could not extract Swift from {doc}")
                file = Path(scratch) / f"{doc.stem}.swift"
                file.write_text(code)
                files.append(file)
            self.assertTrue(files)
            result = subprocess.run(
                [TYPECHECK, *files],
                env={**os.environ, "XROS_DEPLOYMENT_TARGET": "99.0"},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"deployment target {TARGET}", result.stdout)
            self.assertNotIn("warning:", result.stderr)

    def test_future_only_api_is_rejected(self) -> None:
        major, minor = map(int, TARGET.split("."))
        future = f"{major}.{minor + 1}"
        with TemporaryDirectory() as scratch:
            file = Path(scratch) / "FutureProbe.swift"
            file.write_text(
                f"@available(visionOS {future}, *)\n"
                "func requiresFutureRelease() {}\n"
                "func probe() { requiresFutureRelease() }\n"
            )
            result = subprocess.run(
                [TYPECHECK, file],
                env={**os.environ, "XROS_DEPLOYMENT_TARGET": future},
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(f"only available in visionOS {future}", result.stderr)

    def test_swift_actor_transfer_is_diagnosed(self) -> None:
        with TemporaryDirectory() as scratch:
            file = Path(scratch) / "UnsafeTransfer.swift"
            file.write_text(
                """import GameController
import RealityKit

@MainActor
func makeSource(_ device: any GCDevice) async throws {
    _ = try await AnchoringComponent.AccessoryAnchoringSource(device: device)
}
"""
            )
            result = subprocess.run(
                [TYPECHECK, file], check=False, capture_output=True, text=True
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("risks causing data races", result.stderr)

    def test_enclosing_availability(self) -> None:
        output = subprocess.check_output(
            [
                LOOKUP,
                "var highFrameRateTrackingEnabled|class GaussianSplatResource|func glassEffect\\(",
            ],
            text=True,
        )
        matches = output.split("\n[")
        nested = next(
            item for item in matches if "highFrameRateTrackingEnabled" in item
        )
        self.assertRegex(
            nested, r"(?s)struct ReferenceObject.*struct Configuration.*visionOS 27\.0"
        )
        splat = next(item for item in matches if "class GaussianSplatResource" in item)
        self.assertIn("visionOS 27.0", splat)
        glass = next(item for item in matches if "func glassEffect(" in item)
        self.assertIn("visionOS, unavailable", glass)

    def test_missing_swift_match_is_inconclusive(self) -> None:
        output = subprocess.check_output([LOOKUP, "class UIViewController "], text=True)
        self.assertIn("Objective-C", output)

    def test_eval_assertions_match_grading(self) -> None:
        prompts = json.loads((EVALS / "evals.json").read_text())["evals"]
        self.assertEqual({item["id"] for item in prompts}, set(GRADERS))
        with TemporaryDirectory() as scratch:
            for item in prompts:
                with self.subTest(prompt=item["id"]):
                    self.assertIn(f"visionOS {TARGET}", item["prompt"])
                    checks = GRADERS[item["id"]](Path(scratch))
                    self.assertEqual(item["assertions"], [text for text, _ in checks])

    def test_runtime_grader_requires_both_providers(self) -> None:
        code = (EVALS / "inputs/WorkshopSpace.swift").read_text()
        self.assertFalse(check_provider_set(code)[0])
        self.assertFalse(check_provider_set("")[0])
        self.assertFalse(
            check_provider_set(code.replace("run([hands])", "run([world])"))[0]
        )
        fixed = code.replace("run([hands])", "run([hands, world])")
        self.assertTrue(check_provider_set(fixed)[0])
        self.assertFalse(
            check_provider_set(fixed + "\ntry await arSession.run([hands])")[0]
        )

    def test_missing_or_invalid_swift_answers(self) -> None:
        keywords = "SpotLightComponent ReverbComponent GaussianSplatComponent"
        self.assertFalse(check_answer_code(keywords)[0])
        passed, message = check_answer_code(f"```swift\n{keywords}\n```")
        self.assertFalse(passed)
        self.assertNotIn("missing Swift example", message)


if __name__ == "__main__":
    unittest.main()
