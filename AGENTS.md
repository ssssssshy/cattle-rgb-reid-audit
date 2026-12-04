# Repository Guidelines

## Project Structure & Module Organization

The repository is starting from an empty Git history. When adding the first implementation, use the chosen toolchain’s standard layout and document where source code, tests, fixtures, and assets live. Add directories as they become necessary.

## Build, Test, and Development Commands

- `git status --short` lists changed and untracked files. Review the list before staging changes.
- `git diff --check` checks unstaged changes to tracked files for whitespace errors. Use `git diff --cached --check` for staged changes, including newly added files.

Add the exact commands for setup, building, running locally, linting, and testing when the project adopts a toolchain.

## Coding Style & Naming Conventions

Use the chosen language’s standard formatter and naming conventions. Configure indentation and formatting alongside the first implementation so contributors can reproduce them. Use descriptive names for modules, tests, and fixtures, and keep formatting changes scoped to the task.

## Testing Guidelines

Document the test runner, how it discovers tests, and any coverage target when the first suite lands. Run the affected tests before submitting a change. For bug fixes, add a focused regression test when existing tests miss the behavior. Report the commands and outcomes in the pull request.

## Commit & Pull Request Guidelines

With no existing commit convention, use short, imperative subjects such as `Document repository setup`. In pull requests, describe the change and how you verified it, link the relevant issue if one exists, and include screenshots for visible interface changes.

## Performance Checks

Measure bottlenecks and test durations before adjusting execution settings. Use a time-limited comparison on the target machine with representative inputs, warm-up, repeated runs, and realistic worker concurrency. Account for CPU affinity, cgroup limits, available memory, run-to-run variation, and the slowest worker. Prefer lower resource use when timings are close. Save the settings, measurements, and environment, code, and data versions. Check compatibility before reuse and keep settings fixed during experiment runs. Justify and validate changes to algorithm behavior or experiment budgets. Test worker hangs, failures, and cleanup. Use the designated server for heavy benchmarks and report measured results.
