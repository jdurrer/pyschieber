---
type: status
status: in_progress
description: Repository structure normalization has introduced a real CLI entrypoint and removed conflict and duplicate code. Naming and fixture migration remain.
---

# Repository Structure

The project now has a package-owned CLI module in `pyschieber/cli.py`, while the legacy `bin/pyschieber` executable delegates to the same implementation.

The minimum supported Python version is 3.12. Generated profiler output is ignored, the conflict backup source file was removed, and the misspelled CLI player module now forwards to the canonical implementation.

Remaining work:

- Decide whether the camelCase `treePlayer` package and rule-based implementation names should gain snake_case compatibility packages.
- Move runtime and experimental pickle files out of source and test directories or define them as intentional fixtures.
- Remove or archive the `example/_old` experiments and low-level search prototypes.
- Consolidate nested test configuration and caches under root tooling configuration.
- Continue adding module documentation and public API shims where package moves are made.

Validation so far:

- The CLI parser tests pass.
- The package installs in editable mode and builds both source and wheel distributions.
- The installed `pyschieber --help` command resolves to the new CLI module.
- The complete suite collected 351 tests and passed 347. Three IS-MCTS tests fail because dummy game states lack `stiche`. One Card test fails because `Card` fields are mutable despite the test expecting frozen dataclass behavior.
