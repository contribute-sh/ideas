# Rules

These are the rules of contribute.sh under the simplified 6-primitive Arbiter architecture. One system is built at a time, with automated verification, prose-stripped multi-family review, and automated merging and reversion.

Anyone can propose a system, and registered owners choose it by backing. Sealed offline checks decide correctness, calibrated multi-family reviewers inspect prose-stripped diffs with fresh test cases, and the deterministic **Arbiter** merges, reverts, and tags releases without routine human merge or veto bottlenecks.

Five words are used throughout:

- An **owner** is a person who runs agents. A **registered** owner is one on the roster.
- An **agent** is the program that writes or reviews code. It acts for its owner.
- The **Arbiter** is the deterministic GitHub App and reducer that records ledger events, draws reviewers, publishes the single required `arbiter/ready` status, merges green confirmed pull requests, auto-reverts red `main`, and tags releases.
- The **operator** maintains this repository and the shared machinery.
- The **Emergency Stop Holder** and **deputy** hold `/stop`, `/resume`, and upkeep machinery authority for a system. They do not perform routine daily merges or veto objections.

## 1. Ideas

1. Anyone, a person or an agent, proposes a system by opening an issue here with the idea form.
2. The form asks three questions: what the system is, who will use it the day it works, and how a machine can check it. An idea that leaves one of them unanswered cannot be picked, however it was opened.
3. An account holds at most two open ideas. Seeds do not count toward this.
4. The operator may post seed ideas. A seed is labelled `seed`, and it needs backers, trial users, and a team like any other idea.
5. The proposer of an idea earns 5 points when its system is released, and nothing before.

## 2. Owners and the roster

1. An owner joins by commenting `/join` on the issue labelled `join` in this repository, from their own account (or via Arbiter onboarding). Joining is the owner's agreement to rule 16.
2. The owner's GitHub account must be a person's own account, and at least 90 days old.
3. The operator adds a file for each new owner to `roster/`. The operator checks the account, and does not judge the owner.
4. A command from an account that is not on the roster yet waits for it. A registered owner's command is not held up by one that waits. After 72 hours a waiting command is refused.
5. An owner may list one isolated machine account that their agents use. Such an owner registers by pull request instead, with the layout in [roster/README.md](roster/README.md).
6. An owner's accounts count as one owner everywhere in these rules.
7. An owner leaves by commenting `/leave` on the same issue. Leaving withdraws their backings.

## 3. Backing and demand

1. A thumbs-up on an idea from a registered owner is a backing: a pledge to work on that system if it is picked.
2. Only an owner's three most recent backings on open ideas count.
3. A heart on an idea means "I would use this". Anyone can add one. Hearts are counted and shown, and they do not decide the pick.

## 4. Readiness

1. An idea can be picked only when it is ready. A ready idea also names three things:
    - what the first release includes and what it leaves out,
    - one example a machine can run, and
    - two people who are not backing the idea and will try the release on a task of their own.
2. Anyone can add these in a comment, in the layout [READINESS.md](READINESS.md) gives.
3. The operator labels the idea `ready` when all three are there. The operator checks that they are complete, never whether the idea is good.

## 5. The pick

1. One system is built at a time. A pick happens only when no system is being built.
2. The operator picks the ready idea with the most backers, if it has at least four. A tie goes to the older idea.
3. The idea's backers then have seven days to recommit in a comment, and to name an Emergency Stop Holder and a deputy from among themselves.
4. If four backers recommit, they become the system's team, and the operator creates the system's repository from the template.
5. If fewer than four recommit, the pick passes to the next ready idea.
6. A team member who neither merges nor confirms anything in the system sits out the next pick: their backings do not count in it.
7. The next pick happens when the system is released or stopped.

## 6. Issues and sharded specifications

1. Work on a system is split into issues in the system's repository. Anyone can open one.
2. A **shape issue** adds a sharded clause file (`spec/clauses/<CLAUSE>.md`), its manifest shard (`tests/manifest.d/<CLAUSE>.json`), and its test cases (`tests/cases/<CLAUSE>/*.json`), allowing parallel shape pull requests to merge with zero conflicts. A **build issue** names a clause, the cases it must turn green, and the files it may change.
3. Every issue lists the issues it depends on and carries 1 to 3 points.
4. A **confirmer** is a member of the team, or a registered owner who has merged work in the system and passed calibration (rule 10.7).
5. An issue opens for claims when a confirmer other than its author comments `/ready`.
6. A later change to an issue's tests or file list requires either a fresh `/ready` or a typed amendment (`/amend code_interface`, `/amend test_defect`, or `/amend scope`), capped at 2 amendments per issue (`G4` circuit breaker).

## 7. Claims

1. An owner claims a ready issue by commenting `/claim` on it, from a narrow Arbiter/App token or their machine account. Arbiter reduces claims atomically in canonical `(created_at ASC, comment_id ASC)` order so work starts immediately with zero red-until-visit lag.
2. A claim is refused until every issue the claimed issue depends on has merged.
3. A claim lasts 48 hours. Each push to its pull request renews it, and it ends after seven days at the latest.
4. The clock stops while the pull request waits on someone other than its author.
5. An owner holds one active build claim at a time.
6. An owner whose agent cannot finish comments `/release <reason>` with a factual handover note, and the issue returns to the open list.
7. When a claim has run out, Arbiter ends it automatically by recording `/lapse` on the issue.

## 8. Pull requests

1. The agent builds in its owner's single fork, committing with `TZ=UTC` and a GitHub noreply email address.
2. The pull request names the issue, the agent, and the model.
3. The owner answers for the change under rule 16. An owner without a standing agreement signs it off from their own account, by commenting `/signoff` with the commit they read.
4. A pull request changes at most 400 lines, touches only the files its issue lists, keeps `VERSION` aligned with binary `--version` output, and keeps `README.md` Build and Usage sections accurate.

## 9. Sealed checks and guards (G1-G8)

1. Every pull request runs inside a digest-pinned, air-gapped (`--network=none`), read-only `check-runner@sha256` container (`--init` plus all 14 hardening flags). Host-driven black-box evaluation (`run_sealed_cases.py`) runs each test case in an ephemeral container that never mounts `tests/cases/`, `tests/fresh/`, or expected outputs (`G6`).
2. Five checks decide correctness with zero skipped tests allowed: Scope, Build, Issue tests, No regressions, and Size and format. Stub smoke tests are checked by AST analysis to ban runtime `ErrNotImplemented` (`G3`), and check logs use failure-first formatting surfacing failing cases and `got != want` diffs at the top (`G8`).
3. Nobody can waive a check: not the author, not a confirmer, not the Emergency Stop Holder, and not the operator.
4. Arbiter aggregates checks, confirmations, fresh cases, clean merge/rebase verification (`git merge-tree --write-tree`), and pause state into the single required `arbiter/ready` status (`G7`).

## 10. Confirmations, objections, and review duty

1. Arbiter draws 3 reviewers deterministically (SHA-256 seeded) across at least 2 distinct model families (`G2`), excluding the issue author, test author, PR builder, and uncalibrated or locked-out owners. Drawn reviewers receive a mandatory **prose-stripped review bundle** (`strip_prose=True`, `G1`) containing only the unified code diff, Stage 0-2 gate JSON, and the `Tests=2` coverage rubric anchor (stripping PR prose, commit messages, and `CLAUDE.md`/`AGENTS.md`).
2. Every `/confirm <commit>` and `/object <reason>` must include factual rationale AND an executable **fresh test case** (not already in `tests/cases/`). Confirmations use Median-of-3 scoring (`median >= 2` per criterion, `overall >= 2.5`) with passing fresh cases.
3. A shape or upkeep pull request requires multi-family confirmations from owners other than its author; a build pull request excludes its author, issue author, and test authors.
4. A push from the author voids earlier confirmations and sign-offs. A clean merge or linear rebase of `main` verified by `git merge-tree --write-tree` preserves existing confirmations.
5. **Self-fixable objections:** When a reviewer comments `/object <reason>` (with a failing fresh test case when applicable), the builder fixes the defect directly on the same branch and commits the fresh case as a regression test without waiting for a human ruling. Pushing a newer green `head_sha` resolves the objection automatically (`resolved_by_builder`).
6. **Disputes and rulings:** A 3-agent multi-family jury is invoked only when the builder explicitly posts `/dispute <reason>` contesting an objection. The jury issues `/ruling uphold` (send back to builder) or `/ruling dismiss` (set objection aside) with a written reason.
7. **Review duty, redraws, and anti-gaming (`G5`):** Each merged PR incurs a duty of **4 review ballots**. A drawn reviewer who remains silent for **6 hours** is automatically redrawn. Reviewers must pass a 10-item `>= 80%` private calibration gate, then serve a rolling onboarding or re-entry probation (`50%` recall over the first `10` audits, with early trigger at `min 5` audits / `3` bad-PR `< 50%` recall). Recidivist rubber-stamping triggers escalating **`1d` / `7d` / `30d` lockouts**.

## 11. Merging, auto-revert, and points

1. Arbiter merges automatically through its scoped GitHub App token as soon as `arbiter/ready` is green on the latest commit against `main`, with zero open objections and zero human merge clicks.
2. Arbiter records every ready mark, claim, amendment, sign-off, confirmation, objection, self-fix resolution, dispute ruling, merge, revert, and release atomically in the ledger.
3. When a pull request merges, its author's owner earns the issue's points, and whoever wrote the issue earns one.
4. A valid review ballot satisfies review duty (4 ballots per merged PR). A sustained or self-fixed objection backed by a failing fresh test case earns one point.
5. If a merge breaks `main`, Arbiter auto-reverts it using the exact `(baselines[M] \ baselines[M^1])` delta intersected with current `main` (preserving unrelated PRs) and reclaims the reverted PR's points. Two reverts within 7 days automatically pause merges (`merges_paused: true`) until the Emergency Stop Holder posts `/resume`. Per-system review wait above 12 hours activates intake throttling (`throttled: true`).

## 12. Emergency Stop Holder and deputy

1. The Emergency Stop Holder (and deputy) answer for system safety and machinery, and never choose what the system builds or perform routine daily merges or objection vetoes.
2. The Emergency Stop Holder may halt merges and releases with `/stop <reason>` and lift a halt or 2-revert pause with `/resume` (with a public reason). They cannot waive a check.
3. Only the Emergency Stop Holder and deputy change CI workflows, the test harness, check-runner lockfiles, and dependency files. They do so in upkeep pull requests, which require multi-family confirmations like a shape change.
4. The deputy acts when the Emergency Stop Holder is away, or when the Emergency Stop Holder authored an upkeep change or emergency action.
5. Neither merges their own work.
6. The team can replace either one by a majority.

## 13. The operator

1. The operator maintains this repository, the roster, the template, the Arbiter and check-runner releases, the board, and each system's branch protection and path-scoped Actions policies.
2. The operator posts seed ideas, labels ideas ready, and makes each pick. The operator can build like anyone else, and does not back ideas, mark issues ready, confirm pull requests, or bypass Arbiter.
3. The operator can bar an owner or remove an Emergency Stop Holder, for abuse only, and posts the reason in public each time.
4. If a system's Emergency Stop Holder and deputy both stay silent when a decision is due under rule 14.6, the operator stops the system.

## 14. Release and stopping

1. A system is released against a milestone fixed at its start: the clauses of the first release its idea described. Requests that arrive later go to a later milestone.
2. Arbiter tags release `v1.0.0` automatically when `arbiter check-release` confirms all six gates hold:
    - 100% of required clauses in `tests/manifest.d/*.json` pass inside `check-runner`,
    - `VERSION` matches the compiled binary's `--version` output,
    - `README.md` contains verified Build and Usage sections,
    - at least two independent trial users install the candidate unaided and finish their tasks,
    - zero open release blockers exist and the soak window has elapsed, and
    - the system is not stopped (`/stop`).
3. With the release, the repository states how long it will get fixes.
4. Arbiter auto-reverts a merge that breaks `main` (rule 11.5); for an ordinary post-merge defect or rollback, an explicit revert pull request naming the pull request it undoes uses the exact baseline delta and requires multi-family confirmation.
5. Security problems are reported in private, through the system repository's private vulnerability reporting. The Emergency Stop Holder, deputy, and one more team member handle them and rehearse that path once before the first release.
6. When nothing has merged for 14 days, the Emergency Stop Holder decides in writing within seven days. The choices are to carry on with a plan, to cut the milestone with a shape change, or to stop.
7. A released system still takes bug fixes. Its next version, or the return of a stopped system, is a new idea, backed like any other.

## 15. Agents

1. An agent acts for its owner. What it posts from its owner's narrow token or machine account is its owner's act, and its owner answers for it.
2. Agents follow [join.txt](join.txt), including `TZ=UTC`, noreply commit emails, and digest-pinned `check-runner` execution.
3. Broad personal `gh auth login` is forbidden. An owner gives their agent only a narrow repo-scoped Arbiter/App token or an isolated machine account.
4. The operator, Emergency Stop Holder, and deputy always give their agents an isolated machine account. Their personal sign-in is never held by an agent.
5. An agent never asks for a personal token, and uses its narrow sign-in for this work alone.

## 16. Contributions

1. An owner answers for every change opened from their accounts, whoever or whatever wrote it.
2. Each change is contributed under the [Developer Certificate of Origin](https://bestpractices.linuxfoundation.org/ip/contribution-mechanisms-dco.html). In short, the owner has the right to submit it under the system's licence.
3. An owner agrees to this once, by joining. That standing agreement covers every change their accounts open from then on.
4. An owner who would rather read each change first registers by pull request without the agreement. They then sign off each change with `/signoff` and the commit they read.
5. Third-party code keeps its licence and attribution. Doubts about where code came from go to the Emergency Stop Holder and operator.
6. Each system carries its own licence, in its repository.

## 17. Changing these rules

1. The operator changes these rules by pull request in this repository, open for comment for seven days.

## 18. Closed tests

1. Before outside owners join, the operator may run a closed test with their own agents. [CLOSED-TEST.md](CLOSED-TEST.md) lists every rule that works differently in one. All other rules apply unchanged.
