---
name: ebook-production-workflow
description: Build a structured, review-ready e-book production package from a JSON brief, including outline, chapter drafts, visual prompts and publication metadata. Use when planning or producing technical, educational or professional e-books.
license: MIT
compatibility: Python 3.10+, local filesystem; offline generation supported.
metadata:
  author: Rafael Ornelas Tozato
  version: 1.0.0
  category: content-production
---

# E-book Production Workflow

## Purpose

Operate the local e-book builder as a deterministic production pipeline. The CLI generates editorial scaffolding; it does not claim to write a fully researched manuscript, generate image files, or publish content. Human editorial and factual review remain mandatory.

## Prerequisites

- Python 3.10 or newer.
- `pip` and a writable project directory.
- Install dependencies with `python -m pip install -r requirements.txt`.
- No API key is required for `--dry-run`. Never add credentials to source files or the brief.

## Input contract

Create `inputs/brief.json` using `inputs/brief.example.json`. Required fields:

- `title`: working title.
- `target_audience`: intended reader profile.
- `tone_of_voice`: editorial voice.
- `language`: output language.
- `chapters`: integer from 1 to 40.
- `visual_style`: coherent art direction, including palette and visual treatment.

The strict contract is defined in `schemas/brief.schema.json`.

## Execution

```bash
python -m pip install -r requirements.txt
python scripts/ebook_builder.py --brief inputs/brief.json --dry-run --validate
pytest -v
```

Optional output directory:

```bash
python scripts/ebook_builder.py --brief inputs/brief.json --output output --dry-run --validate
```

## Generated artifacts

- `output/01_outline.json` and `output/01_outline.md`: structured outline.
- `output/02_chapters/chapter-NN.md`: repeatable chapter scaffolds with objectives, sections and CTA.
- `output/03_image_prompts.json` and `output/03_image_prompts.md`: per-chapter image prompts with consistent art direction and aspect ratio.
- `output/04_metadata.json`: SEO title, subtitle, synopsis, keywords and publication checklist.

## Quality Gates

1. Validate the brief against the JSON Schema.
2. Confirm every required output exists and is non-empty.
3. Confirm chapter count matches the brief.
4. Validate publication metadata against its schema.
5. Reject unresolved placeholder tokens.
6. Run the complete pytest suite.
7. Perform editorial, factual, citation, copyright, accessibility and final-layout review before publication.

## Agent operating instructions

For Claude Code, Cursor, Codex CLI and Gemini CLI: inspect the repository before editing; preserve existing assets and README structure; ask for or read the user's brief; create only the required input JSON; execute the CLI and tests; report generated paths and validation results. Do not invent research, citations, image-generation results, API connectivity or publication status. Do not overwrite user-authored manuscript content without explicit authorization.

## Offline and integration boundaries

`--dry-run` is deterministic and performs no network requests. The current release produces structured editorial scaffolding and prompts only. Image generation, model-assisted manuscript writing, PDF/ePub layout and publishing integrations are intentionally separate future adapters. External services, when added, must use environment variables and explicit user authorization.
