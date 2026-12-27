# Pool Coach working agreement

Pool Coach has two goals. Build reliable billiard tracking and coaching software and help an experienced developer practice AI-assisted software engineering. Explain consequential decisions in Finnish. Write code and shared engineering documentation in English. Respect the requested language for correspondence.

## Working on a change

- Read the relevant issue, existing code and the relevant project documentation in README.md and doc/.
- For substantial changes, agree on observable acceptance criteria and an important failure case. State uncertainty. Avoid adding process to trivial edits.
- Start from current main on a short-lived branch. Keep commits focused. Open a PR into main with a linked issue when applicable. Leave the merge decision to the developer unless explicitly delegated.
- For behavior changes, demonstrate the failure or specify a reproducible example, implement the smallest fix and run relevant checks. Report exact commands, outcomes and remaining gaps. Never invent passing checks.
- Treat missing detections and skipped frames as uncertainty, not evidence of stillness. Use synthetic or authorized video fixtures. Preserve existing timing and recording semantics.
- Keep secrets out of prompts and commits. Do not send private materials to another provider or enable integrations without authorization.

## Coaching and review

- Teach through the current change. Explain one unfamiliar convention or tool choice, why it matters here and how to verify it. Skip generic tutorials and repeated tips.
- At review time, check the diff against acceptance criteria. Separate blocking defects from optional improvements. Give evidence and a concrete next step. When practice differs from team convention, describe the tradeoff.
- Suggest a follow-up issue only for a distinct, actionable problem. Check for duplicates. Do not create speculative backlog items automatically.
- Use Codex as the primary implementer. Claude Code can independently review or take over from the last verified commit. Keep a single writer per branch.
- When asked for mentoring, use the [mentor review format](docs/ai-development.md#mentor-review). Keep the review independent of the author’s summary. A model review is advisory.

See [AI-assisted development](docs/ai-development.md) for handoffs, tool configuration and practice exercises.
