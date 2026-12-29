# Project templates

Versioned templates for running software and research projects with an AI assistant, one small task per session.

**Latest: [v3.2.0](templates/v3.2.0/).** Use it for every new project.

| Version | What it added | Status |
|---|---|---|
| [v3.2.0](templates/v3.2.0/) | Stale-document check, documentation rules | current |
| [v3.1.0](templates/v3.1.0/) | One-click GitHub update guideline | kept for existing projects |
| [v3.0.0](templates/v3.0.0/) | Verification register, problem register, review mode, prompt library, data register, market research annex | kept for existing projects |
| [v2.0.0](templates/v2.0.0/) | Automatic work modes, task cards, validator, packer | kept for existing projects |
| [v1.0.0](templates/v1.0.0/) | Rulebook, tiered documents, starter prompts | kept for existing projects |
| [v0.1.0](templates/v0.1.0/) | Start file, readme, roadmap, change list | kept for reference |

## Start a project (PowerShell, from the repo folder)
```powershell
Compress-Archive templates\v3.2.0\* "$HOME\Downloads\myproject_v001.zip"
```
Attach the zip in a new chat and follow [`PROMPTS.md`](templates/v3.2.0/PROMPTS.md).

## Audit templates (new)
Session-by-session AI audits of existing projects: see [templates/audit](templates/audit/README.md) and the [audit index](registry/AUDITS.md). First used on aux2note; MPSAS is next.

## Guidelines for all projects
- [One-click GitHub updates](guidelines/GITHUB_UPDATES.md)
- [Keeping documents current](guidelines/DOCS_FRESHNESS.md)

## Repository layout
| Path | Contents |
|---|---|
| `templates/` | One folder per released version, never edited after release |
| `registry/PROJECTS.md` | Which project uses which version |
| `templates/audit/` | Audit templates, versioned on their own |
| `registry/AUDITS.md` | Audit state of each project |
| `maintenance/` | Repository check |
| Other top-level template files | The original v2.0.0 copy, left in place; use `templates/` instead |

See [CHANGELOG.md](CHANGELOG.md) and [MAINTAINING.md](MAINTAINING.md).
