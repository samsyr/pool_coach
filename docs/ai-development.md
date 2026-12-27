# Learning AI-assisted engineering through Pool Coach

Use actual engineering decisions as the curriculum. The developer owns the acceptance criteria and final decision. Codex normally implements. Claude Code supplies a second perspective or continues the same branch when needed.

## Where context belongs

| Mechanism | Put here | Why |
| --- | --- | --- |
| [AGENTS.md](../AGENTS.md) | Durable, shared project rules | Gives each fresh session a short working agreement. Narrower instructions belong near relevant files when they genuinely differ. |
| [CLAUDE.md](../CLAUDE.md) | Import of the shared rules plus Claude-specific behavior | Avoids two copies drifting apart. Use /memory in Claude Code to inspect what loaded. |
| [Codex mentor](../.codex/agents/mentor.toml) | Role, review boundaries and output | Defines an on-demand specialist. It does not schedule reviews or isolate permissions. |
| Issue | Problem, example, non-goals and acceptance criteria | Carries task intent across tools and sessions. |
| [PR template](../.github/pull_request_template.md) | What changed, checks, risks and reviewer focus | Preserves evidence and the human decision. GitHub uses the template once it is on the default branch. |
| Tests and CI | Repeatable checks with a clear pass condition | Enforces behavior that prose alone cannot guarantee. |
| Skills, hooks and MCP | Repeatable procedures, event-triggered commands and tool connections respectively | Add only when a specific repeated task justifies access and maintenance. Review permissions before enabling. |

Keep short-lived progress in the issue or PR. Keep enduring design decisions in the relevant design document. Never rely on one assistant's personal memory as the handoff.

## One change, one lesson

1. **Frame the problem.** Write one input, expected result and failure case yourself before reading a proposed implementation.
2. **Inspect the starting point.** Run `git status --short --branch`. Preserve local edits. From a clean checkout update main with `git switch main` and `git pull --ff-only`. Create a focused branch with `git switch -c feat/shot-detection` for the example below.
3. **Implement and verify.** Ask Codex for the smallest change. Predict the result of a boundary case and run it independently. Inspect `git diff` and `git diff --cached` before committing. Keep unrelated refactors separate.
4. **Open a PR.** Push the branch, link the issue and paste reproducible results. Compare the committed change with the target using `git fetch origin` and `git diff origin/main...HEAD`. Review uncommitted changes separately.
5. **Get a second perspective.** Start a fresh review session. Supply the issue, base and head. Ask for the strongest counterexample before sharing the author's reasoning. Reproduce findings before accepting fixes.
6. **Decide.** The developer reviews the final diff and checks, then merges or requests changes. For a solo repository, avoid mandatory second-person approval that no one can supply. Prefer squash merge when intermediate commits are only work notes.
7. **Reflect briefly.** Record one decision you can defend in an interview, the alternative you rejected and what evidence changed your mind. Keep confidential examples private.

## Mentor review

In a fresh Codex session on the branch containing the mentor definition, ask:

> Käytä mentor-agenttia. Katselmoi tämän haaran erot origin/main-haaraan nähden ja vertaa niitä issuen hyväksymisehtoihin. Älä muuta tiedostoja. Opeta minulle yksi tähän muutokseen liittyvä käytäntö.

If the client does not expose custom agents, ask Codex or Claude Code to follow this section directly. For a review without write access, restrict the parent session permissions as well. A role description is an instruction, not a permission boundary.

- **Evidence:** identify the reviewed revision, scope and checks actually run.
- **Findings:** list blockers first with a location, scenario and reproducible check. Label suggestions separately. A clean review is acceptable.
- **Lesson:** connect one convention to an actual decision in this diff. Distinguish tool behavior from a team preference.
- **Exercise:** leave one small prediction or verification for the developer. Propose a separate issue only when it has a clear acceptance criterion.

The mentor runs on request. At the end of every few PRs, ask it to compare recurring findings and suggest one improvement to the working agreement. Automated checks belong in CI. A scheduled review needs a separate trigger.

## Practice exercise: missing ball detections

A moving ball disappears briefly from tracking. Define an acceptance example before implementation: missing observations must not count toward the stillness interval or falsely complete a shot. Use synthetic timestamped observations and verify the existing behavior before proposing changes. Ask the independent reviewer to test a boundary case involving skipped frames. Compare reproducible findings and your ability to explain them.

## Switching tools

Commit a coherent checkpoint or identify uncommitted files explicitly. Pass the next tool only the minimum authorized context. Never have two sessions editing the same worktree concurrently.

> Issue and expected behavior · branch and SHA · changed files · checks and outcomes · unresolved decision · next smallest action

For a review, omit the author's proposed solution until the reviewer has formed an independent view. If the second tool is unavailable, use a fresh session with the same evidence.

## Automated quality feedback

Use existing tests and CI first. Do not enable external analysis services without authorization. A passing quality gate cannot prove that a shot was correctly recorded.

[Codex instructions](https://developers.openai.com/codex/guides/agents-md/) · [Codex agents](https://developers.openai.com/codex/subagents/) · [Claude Code memory](https://code.claude.com/docs/en/memory)
