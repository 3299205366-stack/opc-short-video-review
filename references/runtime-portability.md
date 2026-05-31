# Runtime Portability

Use this reference when installing, packaging, or modifying this skill for multiple agent runtimes.

## Common Format

The portable core is:

```text
opc-short-video-review/
  SKILL.md
  references/
  scripts/
  assets/
  case-library/
```

Keep `SKILL.md` frontmatter minimal:

```yaml
---
name: opc-short-video-review
description: ...
---
```

Avoid required platform-only frontmatter such as custom tool declarations, OS filters, or UI metadata in `SKILL.md`. Put optional UI metadata in sidecar files such as `agents/openai.yaml`.

## Install Roots

| Runtime | Typical install location | Notes |
| --- | --- | --- |
| Codex | `~/.codex/skills/opc-short-video-review/SKILL.md` | Supports bundled `references/`, `scripts/`, `assets/`; keep `SKILL.md` concise. |
| Claude Code | `~/.claude/skills/opc-short-video-review/SKILL.md` or `.claude/skills/...` | Folder name controls slash command in many layouts; supporting files are fine. |
| OpenClaw | `~/.openclaw/skills/opc-short-video-review/SKILL.md` or `~/.agents/skills/...` | Uses AgentSkills-compatible folders; avoid depending on Codex-only metadata. |
| Hermes | `~/.hermes/skills/opc-short-video-review/SKILL.md` | Supports `SKILL.md` with supporting files; single-file URL installs cannot include references/scripts. |

If a runtime uses project-local skills, copy the whole folder, not only `SKILL.md`.

## Script Execution

Run scripts only when:

- the runtime has a shell tool,
- the file is local and readable,
- the user has not asked for no execution,
- the script path can be resolved relative to the skill directory.

Portable command pattern:

```bash
python3 <skill-dir>/scripts/analyze_metrics.py <csv-path>
```

Runtime-specific conveniences, when available:

- Claude Code may expose `${CLAUDE_SKILL_DIR}`.
- Codex can use the absolute skill path after locating it.
- Hermes/OpenClaw may run from a different working directory, so avoid assuming `./scripts/...` unless the skill folder is current.

## Persistence Rules

Case-library updates are optional state. To stay safe across runtimes:

- Read `case-library/calibration-notes.md` if present.
- Return proposed case entries in the answer by default.
- Write to `case-library/` only after the user explicitly asks to save or update experience.
- Do not run `git add`, `git commit`, or package publishing commands unless explicitly asked.

## Optional Agent Bridge

Some coding agents read a project-level `AGENTS.md`, `CLAUDE.md`, or similar always-on instruction file. Do not require those files for the skill to work. If a user wants one, provide this small snippet to merge into their existing project instruction file:

```markdown
When tasks involve short-video scripts, hook/title variants, or post-publish analytics, use the `opc-short-video-review` skill and follow its SKILL.md workflow. For CSV analytics, run `scripts/analyze_metrics.py` from the skill folder when a local file path is available.
```

## Packaging

For folder-based runtimes, distribute the folder as-is or zip it. If exporting a `.skill` archive, zip the folder root so the archive expands to:

```text
opc-short-video-review/SKILL.md
opc-short-video-review/references/...
```

For single-file registries or direct URL installs, create a trimmed `SKILL.md` that inlines the essential workflow and omit scripts/case-library features.
