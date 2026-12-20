# Agent instructions

## STOP — All post-1.6.x work has moved to the monorepo

All ongoing development (Daemonarchy 1.7 and later) takes place in the unified
monorepo:

- **Canonical repository:** `https://github.com/jordanhubbard/daemonarchy` (`main`)

Do **not** open PRs or land new 1.7+ changes on this repository's `main` branch.
Direct all subsequent changes to `jordanhubbard/daemonarchy`.

The **only** active resident of the pre-monorepo multi-repository layout is
maintenance for **`1.6.x` releases** (e.g., `release/1.6*`), which still use
the legacy repository structure.

Follow [SKILL.md](SKILL.md) for original ports authority and native evidence.

<!-- CODEGRAPH_START -->
## CodeGraph

When a `.codegraph/` index exists, use `codegraph explore` or the CodeGraph MCP
before grep or file reads to understand or locate code. Without an index, use
normal tools; do not create one unless the operator requests it.
<!-- CODEGRAPH_END -->
