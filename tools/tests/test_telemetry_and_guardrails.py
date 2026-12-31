"""Zero-external-dependency unittest suite for round.py telemetry/no-op detection and agent.sh/join.txt guardrails.

Run: python3 -m unittest discover -s tools/tests -p 'test_telemetry_and_guardrails.py' -v
"""
from __future__ import annotations

import json
import os
import pathlib
import stat
import subprocess
import sys
import tempfile
import unittest

TOOLS_DIR = pathlib.Path(__file__).resolve().parents[1]
IDEAS_DIR = TOOLS_DIR.parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import round as rounds  # noqa: E402

EXPECTED_TELEMETRY_KEYS = {
    "ts_utc",
    "owner",
    "task",
    "duration_s",
    "exit_code",
    "outcome",
    "changed",
    "token_spend_usd",
}


class TestNoopDetection(unittest.TestCase):
    def setUp(self) -> None:
        self.base_snap = {
            "commits": ["refs/heads/main " + "a" * 40],
            "prs": [[1, "open", "a" * 40, "2026-12-29T00:00:00Z", "bodyhash1"]],
            "issues": [[1, "open", "2026-12-29T00:00:00Z", "issuehash1"]],
            "comments": [[10, "2026-12-29T00:00:00Z", "commenthash1"]],
            "observed": True,
        }

    def test_exit_zero_without_change_is_did_nothing(self) -> None:
        for task in ("build", "take", "confirm", "fix", "self-fix", "claim", "write", "back", ""):
            outcome, changed = rounds.detect_noop(self.base_snap, dict(self.base_snap), 0, task=task)
            self.assertEqual(outcome, "did_nothing", task)
            self.assertFalse(changed, task)

    def test_exit_zero_with_commit_pr_issue_or_comment_change_is_done(self) -> None:
        variants = [
            {"commits": ["refs/heads/main " + "b" * 40]},
            {"prs": [[1, "open", "b" * 40, "2026-12-29T00:01:00Z", "bodyhash1"]]},
            {"issues": [[1, "open", "2026-12-29T00:01:00Z", "issuehash2"]]},
            {"comments": [[10, "2026-12-29T00:00:00Z", "commenthash1"], [11, "2026-12-29T00:01:00Z", "new"]]},
        ]
        for delta in variants:
            after = self.base_snap | delta
            outcome, changed = rounds.detect_noop(self.base_snap, after, 0, task="build")
            self.assertEqual(outcome, "done", delta)
            self.assertTrue(changed, delta)

    def test_readonly_tasks_not_marked_noop(self) -> None:
        for task in ("check", "try"):
            outcome, changed = rounds.detect_noop(self.base_snap, dict(self.base_snap), 0, task=task)
            self.assertEqual(outcome, "done", task)
            self.assertFalse(changed, task)

    def test_nonzero_exit_and_timeout(self) -> None:
        outcome, changed = rounds.detect_noop(self.base_snap, dict(self.base_snap), 1, task="build")
        self.assertEqual(outcome, "failed")
        self.assertFalse(changed)

        outcome, changed = rounds.detect_noop(self.base_snap, dict(self.base_snap), None, task="build")
        self.assertEqual(outcome, "timeout")
        self.assertFalse(changed)

    def test_pulls_alias_supported(self) -> None:
        before = {"commits": [], "pulls": [], "issues": [], "comments": []}
        after = {"commits": [], "pulls": [[2, "open"]], "issues": [], "comments": []}
        outcome, changed = rounds.detect_noop(before, after, 0, task="take")
        self.assertEqual((outcome, changed), ("done", True))


class TestSpendParsingAndTelemetry(unittest.TestCase):
    def test_parse_spend_usd_variants(self) -> None:
        self.assertEqual(rounds.parse_spend_usd('{"total_cost_usd": 0.1234}', env={}), 0.1234)
        self.assertEqual(rounds.parse_spend_usd('{"token_spend_usd": 0.045}', env={}), 0.045)
        self.assertEqual(rounds.parse_spend_usd("Done!\nTotal cost: $0.0875\n", env={}), 0.0875)
        self.assertEqual(rounds.parse_spend_usd("Cost-USD: 0.02\n", env={}), 0.02)
        self.assertEqual(rounds.parse_spend_usd("step1 cost=$0.01\nfinal total cost: $0.095\n", env={}), 0.095)
        self.assertEqual(rounds.parse_spend_usd("no cost line", env={"TOKEN_SPEND_USD": "$0.33"}), 0.33)
        self.assertEqual(rounds.parse_spend_usd("no cost line", env={"AGENT_TOKEN_SPEND_USD": "0.14"}), 0.14)
        self.assertIsNone(rounds.parse_spend_usd("plain output without numbers", env={}))

    def test_append_telemetry_schema_and_append_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "round" / "tasks.jsonl"
            rec1 = rounds.append_telemetry(
                path,
                owner="claude-a",
                task="build",
                duration_s=1.23456,
                exit_code=0,
                outcome="did_nothing",
                changed=False,
                token_spend_usd=None,
            )
            rec2 = rounds.append_telemetry(
                path,
                owner="codex-a",
                task="confirm",
                duration_s=2.5,
                exit_code=0,
                outcome="done",
                changed=True,
                token_spend_usd=0.042,
            )
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 2)
            parsed = [json.loads(line) for line in lines]
            for item in parsed:
                self.assertEqual(set(item.keys()), EXPECTED_TELEMETRY_KEYS)
                self.assertTrue(item["ts_utc"].endswith("Z"))
            self.assertEqual(parsed[0]["owner"], "claude-a")
            self.assertEqual(parsed[0]["outcome"], "did_nothing")
            self.assertIs(parsed[0]["changed"], False)
            self.assertIsNone(parsed[0]["token_spend_usd"])
            self.assertEqual(parsed[1]["owner"], "codex-a")
            self.assertEqual(parsed[1]["outcome"], "done")
            self.assertIs(parsed[1]["changed"], True)
            self.assertEqual(parsed[1]["token_spend_usd"], 0.042)
            self.assertEqual(parsed[0], rec1)
            self.assertEqual(parsed[1], rec2)

    def test_runner_live_noop_retry_and_telemetry_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            ideas = root / "ideas"
            (ideas / "tools").mkdir(parents=True)
            (ideas / "roster").mkdir()
            for rel in ("tools/agent.sh", "join.txt", "RULES.md"):
                (ideas / rel).write_text((IDEAS_DIR / rel).read_text(encoding="utf-8"), encoding="utf-8")
            (ideas / "roster" / "claude-a.yml").write_text(
                "name: claude-a\ntest: true\naccounts:\n  - login: ops-bot\n    id: 900\n    kind: machine\n",
                encoding="utf-8",
            )
            repo_dir = root / "work" / "claude-a" / "widget"
            repo_dir.mkdir(parents=True)
            subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=repo_dir, check=True)
            subprocess.run(["git", "config", "user.name", "claude-a"], cwd=repo_dir, check=True)
            subprocess.run(["git", "config", "user.email", "900+ops-bot@users.noreply.github.com"], cwd=repo_dir, check=True)
            (repo_dir / "README.md").write_text("# widget\n", encoding="utf-8")
            subprocess.run(["git", "add", "-A"], cwd=repo_dir, check=True)
            subprocess.run(["git", "commit", "--quiet", "-m", "init"], cwd=repo_dir, check=True)

            place = rounds.Place(ideas)
            rounds.write_names(place, "ops-bot", "opal/ideas", "opal/widget")

            bins = root / "bin"
            bins.mkdir()
            gh_stub = bins / "gh"
            gh_stub.write_text("#!/bin/sh\necho ops-bot\n", encoding="utf-8")
            gh_stub.chmod(0o755)
            claude_stub = bins / "claude"
            claude_stub.write_text(
                "#!/bin/sh\n"
                'if [ "${DO_COMMIT:-0}" = "1" ]; then\n'
                "  echo 'ok' >> README.md\n"
                "  git add README.md\n"
                "  git commit --quiet -m 'real work'\n"
                "  echo 'Total cost: $0.0315'\n"
                "else\n"
                '  echo "exited zero without changing anything"\n'
                "fi\n",
                encoding="utf-8",
            )
            claude_stub.chmod(0o755)

            base_env = dict(os.environ) | {"PATH": f"{bins}:{os.environ['PATH']}"}
            snap_fn = lambda _turn: rounds.snapshot_github_state(repo=None, repo_dir=repo_dir, env=base_env)
            book = rounds.Book(place.own / "state.json")
            turn = rounds.Turn("claude-a", "build", ("7",), "claimed", "build:7:claude-a")

            # Attempt 1: exits 0 with no repo change -> did_nothing -> scheduler keeps turn retryable!
            runner1 = rounds.Runner(place, 1, 2.0, base=base_env | {"DO_COMMIT": "0"}, snapshot_fn=snap_fn)
            res1 = runner1.run(turn)
            self.assertEqual(res1["code"], 0)
            self.assertEqual(res1["outcome"], "did_nothing")
            self.assertTrue(res1["did_nothing"])
            self.assertFalse(res1["changed"])
            self.assertIn("did nothing", rounds.outcome(res1))
            book.record(turn, res1["code"] == 0 and not res1["did_nothing"])
            self.assertTrue(book.may(turn.key))  # retriable because did_nothing is not marked done

            # Attempt 2: exits 0 and commits -> done with spend extracted!
            runner2 = rounds.Runner(place, 2, 2.0, base=base_env | {"DO_COMMIT": "1"}, snapshot_fn=snap_fn)
            res2 = runner2.run(turn)
            self.assertEqual(res2["code"], 0)
            self.assertEqual(res2["outcome"], "done")
            self.assertFalse(res2["did_nothing"])
            self.assertTrue(res2["changed"])
            self.assertEqual(res2["token_spend_usd"], 0.0315)
            book.record(turn, res2["code"] == 0 and not res2["did_nothing"])
            self.assertFalse(book.may(turn.key))

            rows = [json.loads(line) for line in place.telemetry.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["outcome"], "did_nothing")
            self.assertIs(rows[0]["changed"], False)
            self.assertIsNone(rows[0]["token_spend_usd"])
            self.assertEqual(rows[1]["outcome"], "done")
            self.assertIs(rows[1]["changed"], True)
            self.assertEqual(rows[1]["token_spend_usd"], 0.0315)

    def test_plan_building_dispatches_self_fix_on_objected_pr(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            book = rounds.Book(pathlib.Path(tmp) / "state.json")
            planner = rounds.Planner(["claude-a", "codex-a"], book)
            data = {
                "issues": [
                    {"number": 90, "state": "waits-for", "who": "nobody", "why": "busy", "text": "t90"},
                    {"number": 91, "state": "waits-for", "who": "nobody", "why": "busy", "text": "t91"},
                ],
                "pulls": [
                    {
                        "number": 11,
                        "head": "c" * 40,
                        "state": "objected",
                        "who": "codex-a",
                        "why": "fresh case tests/fresh/c03-double-open.json failed on {{x}",
                    }
                ],
                "confirmers": ["claude-a", "codex-a"],
                "merged": [],
                "claims": {},
                "posted_claims": {},
            }
            rounds.plan_building(data, planner)
            self.assertEqual(len(planner.turns), 1)
            turn = planner.turns[0]
            self.assertEqual((turn.name, turn.task, turn.args[0]), ("codex-a", "self-fix", "11"))
            self.assertIn("without waiting for a human ruling", turn.args[1])


class TestAgentAndDocGuardrails(unittest.TestCase):
    def _make_room(self, tmp: str) -> tuple[pathlib.Path, pathlib.Path]:
        root = pathlib.Path(tmp) / "room"
        ideas = root / "ideas"
        (ideas / "tools").mkdir(parents=True)
        (ideas / "roster").mkdir()
        for rel in ("tools/agent.sh", "join.txt", "RULES.md"):
            (ideas / rel).write_text((IDEAS_DIR / rel).read_text(encoding="utf-8"), encoding="utf-8")
        (ideas / "roster" / "codex-a.yml").write_text(
            "name: codex-a\ntest: true\naccounts:\n  - login: ops-bot\n    id: 900\n    kind: machine\n",
            encoding="utf-8",
        )
        (root / "names.sh").write_text(
            "MACHINE=ops-bot\nMACHINE_ID=900\nIDEAS=opal/ideas\nREPO=widget\nSYSTEM=opal/widget\n",
            encoding="utf-8",
        )
        clone = root / "work" / "codex-a" / "widget"
        clone.mkdir(parents=True)
        subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=clone, check=True)
        return root, ideas

    def _print_prompt(self, ideas: pathlib.Path, *args: str) -> str:
        done = subprocess.run(
            ["sh", str(ideas / "tools" / "agent.sh"), "--print", *args],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_agent_print_guardrails_for_write_build_confirm_selffix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _root, ideas = self._make_room(tmp)

            write_prompt = self._print_prompt(ideas, "codex-a", "write", "add clause C02")
            self.assertIn("TZ=UTC", write_prompt)
            self.assertIn("users.noreply.github.com", write_prompt)
            self.assertIn("Never run gh auth login", write_prompt)
            self.assertIn("spec/clauses/", write_prompt)
            self.assertIn("tests/manifest.d/", write_prompt)
            self.assertIn("VERSION", write_prompt)
            self.assertIn("README.md", write_prompt)

            build_prompt = self._print_prompt(ideas, "codex-a", "build", "4")
            self.assertIn("spec/clauses/", build_prompt)
            self.assertIn("tests/manifest.d/", build_prompt)
            self.assertIn("VERSION", build_prompt)
            self.assertIn("README.md", build_prompt)
            self.assertIn("check-runner", build_prompt)
            self.assertIn("TZ=UTC", build_prompt)

            confirm_prompt = self._print_prompt(ideas, "codex-a", "confirm", "9")
            self.assertIn("prose-stripped review diff only (G1)", confirm_prompt)
            self.assertIn("fresh test case JSON", confirm_prompt)
            self.assertIn("tests/fresh/", confirm_prompt)
            self.assertIn("rationale", confirm_prompt)

            selffix_prompt = self._print_prompt(ideas, "codex-a", "self-fix", "9", "fails on {{x}")
            self.assertIn("self-fixable objection", selffix_prompt)
            self.assertIn("without waiting for a human ruling", selffix_prompt)
            self.assertIn("/dispute", selffix_prompt)
            self.assertIn("regression", selffix_prompt)
            self.assertIn("tests/fresh/", selffix_prompt)
            self.assertIn("resolved_by_builder", selffix_prompt)

            selffix_default = self._print_prompt(ideas, "codex-a", "self-fix", "9")
            self.assertIn("pull request #9", selffix_default)

    def test_agent_runtime_enforces_tz_utc_and_noreply_email(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, ideas = self._make_room(tmp)
            clone = root / "work" / "codex-a" / "widget"
            # Seed a personal email that agent.sh must override with noreply
            subprocess.run(["git", "config", "--local", "user.email", "leak@example.com"], cwd=clone, check=True)

            bins = root / "bins"
            bins.mkdir()
            (bins / "gh").write_text("#!/bin/sh\necho ops-bot\n", encoding="utf-8")
            (bins / "gh").chmod(0o755)
            out_file = root / "env.out"
            (bins / "codex").write_text(
                f'#!/bin/sh\nenv > "{out_file}"\ngit config --local --get user.email >> "{out_file}"\n',
                encoding="utf-8",
            )
            (bins / "codex").chmod(0o755)

            env = dict(os.environ) | {"PATH": f"{bins}:{os.environ['PATH']}", "TZ": "Asia/Tokyo"}
            done = subprocess.run(
                ["sh", str(ideas / "tools" / "agent.sh"), "codex-a", "build", "7"],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            lines = out_file.read_text(encoding="utf-8").splitlines()
            self.assertIn("TZ=UTC", lines)
            self.assertIn("GIT_AUTHOR_EMAIL=900+ops-bot@users.noreply.github.com", lines)
            self.assertIn("GIT_COMMITTER_EMAIL=900+ops-bot@users.noreply.github.com", lines)
            self.assertIn("GIT_TERMINAL_PROMPT=0", lines)
            self.assertIn("GH_PROMPT_DISABLED=1", lines)
            self.assertEqual(lines[-1], "900+ops-bot@users.noreply.github.com")

    def test_join_txt_rules_md_and_httpsig_seed(self) -> None:
        join_txt = (IDEAS_DIR / "join.txt").read_text(encoding="utf-8")
        for token in (
            "Broad `gh auth login` is EXPLICITLY FORBIDDEN",
            "TZ=UTC",
            "@users.noreply.github.com",
            "--init",
            "--network=none",
            "--read-only",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--pids-limit=256",
            "--memory=512m",
            "--memory-swap=512m",
            "--cpus=1",
            "/tmp:rw,noexec,nosuid,size=128m",
            "/scratch:rw,noexec,nosuid,size=64m",
            "/build:rw,exec,nosuid,nodev,size=256m",
            "--user 10001:10001",
            "fresh test case",
            "self-fixable objection",
            "/dispute",
            "spec/clauses/",
            "tests/manifest.d/",
            "tests/cases/",
        ):
            self.assertIn(token, join_txt)

        rules_md = (IDEAS_DIR / "RULES.md").read_text(encoding="utf-8")
        for token in (
            "Emergency Stop Holder",
            "4 review ballots",
            "6 hours",
            "probation",
            "1d",
            "7d",
            "30d",
            "G1",
            "G8",
            "arbiter/ready",
        ):
            self.assertIn(token, rules_md)

        self.assertTrue((IDEAS_DIR / "seeds" / "httpsig.md").is_file())
        self.assertIn("httpsig.md", (IDEAS_DIR / "seeds" / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
