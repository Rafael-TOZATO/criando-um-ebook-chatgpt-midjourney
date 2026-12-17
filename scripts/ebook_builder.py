#!/usr/bin/env python3
"""Offline-first CLI for generating a review-ready e-book production package."""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = ["title", "target_audience", "tone_of_voice", "language", "chapters", "visual_style"]
PLACEHOLDERS = re.compile(r"\\b(TODO|TBD|INSERT_[A-Z0-9_]+|YOUR_[A-Z0-9_]+|PLACEHOLDER)\\b", re.I)

class BriefError(ValueError):
    pass

def load_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise BriefError(f"Não foi possível ler JSON em {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise BriefError("O brief deve ser um objeto JSON.")
    return data

def validate_brief(brief: dict[str, Any], schema_path: Path | None = None) -> None:
    missing = [key for key in REQUIRED if key not in brief or brief[key] in (None, "", [], {})]
    if missing:
        raise BriefError("Campos obrigatórios ausentes ou vazios: " + ", ".join(missing))
    if not isinstance(brief["chapters"], int) or isinstance(brief["chapters"], bool) or not 1 <= brief["chapters"] <= 40:
        raise BriefError("'chapters' deve ser um inteiro entre 1 e 40.")
    for key in ("title", "target_audience", "tone_of_voice", "language", "visual_style"):
        if not isinstance(brief[key], str) or not brief[key].strip():
            raise BriefError(f"'{key}' deve ser uma string não vazia.")
    if schema_path and schema_path.exists():
        try:
            import jsonschema
            jsonschema.validate(brief, load_json(schema_path))
        except ImportError:
            raise BriefError("Dependência jsonschema ausente. Instale requirements.txt.")
        except Exception as exc:
            raise BriefError(f"Brief incompatível com o schema: {exc}") from exc

def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-") or "ebook"

def build_outline(brief: dict[str, Any]) -> dict[str, Any]:
    chapters = []
    for n in range(1, brief["chapters"] + 1):
        chapters.append({"number": n, "title": f"Capítulo {n:02d} — Tema a definir", "objective": f"Desenvolver uma dimensão essencial de {brief['title']} para {brief['target_audience']}.", "sections": ["Contextualização", "Conceitos fundamentais", "Aplicação prática", "Síntese e próximos passos"], "cta": "Aplique o conceito apresentado e registre os principais aprendizados."})
    return {"title": brief["title"], "audience": brief["target_audience"], "language": brief["language"], "chapters": chapters}

def render_outline_md(outline: dict[str, Any]) -> str:
    lines = [f"# {outline['title']}", "", f"**Público-alvo:** {outline['audience']}  ", f"**Idioma:** {outline['language']}", "", "## Sumário"]
    for c in outline["chapters"]:
        lines += [f"{c['number']:02d}. {c['title']}", f"   - Objetivo: {c['objective']}"]
    return "\\n".join(lines) + "\\n"

def build_prompts(brief: dict[str, Any], outline: dict[str, Any]) -> dict[str, Any]:
    style = brief["visual_style"]
    return {"global_style": style, "aspect_ratio": "3:2", "prompts": [{"chapter": c["number"], "prompt": f"Editorial book illustration for '{brief['title']}', chapter {c['number']}: {c['title']}. Audience: {brief['target_audience']}. Visual direction: {style}. Cohesive art direction, deliberate composition, strong focal hierarchy, publication-quality detail, no text, no lettering, consistent palette across the series --ar 3:2"} for c in outline["chapters"]]}

def build_metadata(brief: dict[str, Any]) -> dict[str, Any]:
    words = [w for w in slugify(brief["title"]).split("-") if len(w) >= 2]
    return {"seo_title": brief["title"][:60], "subtitle": f"Um guia {brief['tone_of_voice']} para {brief['target_audience']}", "synopsis": f"{brief['title']} apresenta uma abordagem estruturada, em {brief['language']}, para {brief['target_audience']}. O conteúdo foi planejado para leitura, revisão editorial e aplicação prática.", "keywords": list(dict.fromkeys([*words, "ebook", "guia", "aprendizagem"])), "publication_checklist": ["Revisar precisão factual e referências", "Concluir o texto integral de cada capítulo", "Revisar ortografia, clareza e consistência", "Validar direitos de uso de imagens e fontes", "Conferir diagramação, acessibilidade e metadados", "Exportar e revisar o PDF/ePub final"]}

def render_chapter(chapter: dict[str, Any], brief: dict[str, Any]) -> str:
    sections = "\\n\\n".join(f"## {s}\\n\\nDesenvolva esta seção em tom {brief['tone_of_voice']}, considerando o público {brief['target_audience']}. Inclua explicações, exemplos verificáveis e transições claras." for s in chapter["sections"])
    return f"# {chapter['title']}\\n\\n## Objetivo do capítulo\\n\\n{chapter['objective']}\\n\\n{sections}\\n\\n## Chamada para ação\\n\\n{chapter['cta']}\\n"

def audit(output: Path, schema_path: Path, expected_chapters: int) -> list[str]:
    errors = []
    required = [output/"01_outline.json", output/"01_outline.md", output/"03_image_prompts.json", output/"03_image_prompts.md", output/"04_metadata.json"]
    for p in required:
        if not p.is_file() or not p.read_text(encoding="utf-8").strip(): errors.append(f"Arquivo ausente ou vazio: {p.relative_to(output)}")
    chapters = sorted((output/"02_chapters").glob("*.md")) if (output/"02_chapters").exists() else []
    if len(chapters) != expected_chapters: errors.append(f"Quantidade de capítulos incorreta: esperado {expected_chapters}, encontrado {len(chapters)}")
    for p in [*required, *chapters]:
        if p.exists() and PLACEHOLDERS.search(p.read_text(encoding="utf-8")): errors.append(f"Placeholder não resolvido: {p.relative_to(output)}")
    for name in ("01_outline.json", "03_image_prompts.json", "04_metadata.json"):
        p = output/name
        if p.exists():
            try:
                data = load_json(p)
                if name == "04_metadata.json":
                    import jsonschema
                    jsonschema.validate(data, load_json(schema_path))
                elif not isinstance(data, dict):
                    errors.append(f"JSON deve conter objeto: {name}")
            except Exception as exc: errors.append(f"JSON inválido em {name}: {exc}")
    return errors

def run(brief_path: Path, output: Path, dry_run: bool, validate: bool) -> int:
    brief = load_json(brief_path)
    validate_brief(brief, ROOT/"schemas"/"brief.schema.json")
    outline = build_outline(brief)
    prompts = build_prompts(brief, outline)
    metadata = build_metadata(brief)
    output.mkdir(parents=True, exist_ok=True)
    (output/"01_outline.json").write_text(json.dumps(outline, ensure_ascii=False, indent=2)+"\\n", encoding="utf-8")
    (output/"01_outline.md").write_text(render_outline_md(outline), encoding="utf-8")
    chapter_dir = output/"02_chapters"; chapter_dir.mkdir(exist_ok=True)
    for c in outline["chapters"]:
        (chapter_dir/f"chapter-{c['number']:02d}.md").write_text(render_chapter(c, brief), encoding="utf-8")
    (output/"03_image_prompts.json").write_text(json.dumps(prompts, ensure_ascii=False, indent=2)+"\\n", encoding="utf-8")
    (output/"03_image_prompts.md").write_text("# Prompts visuais\\n\\n"+"\\n\\n".join(f"## Capítulo {p['chapter']}\\n\\n{p['prompt']}" for p in prompts["prompts"])+"\\n", encoding="utf-8")
    (output/"04_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+"\\n", encoding="utf-8")
    print(f"Artefatos gerados em {output} ({'offline/determinístico' if dry_run else 'modo local sem integrações externas'}).")
    if validate:
        errors = audit(output, ROOT/"schemas"/"metadata.schema.json", brief["chapters"])
        if errors:
            print("QUALITY GATE: FAIL\\n- " + "\\n- ".join(errors), file=sys.stderr); return 1
        print("QUALITY GATE: PASS")
    return 0

def main() -> int:
    parser = argparse.ArgumentParser(description="Gera a estrutura editorial de um e-book a partir de um brief JSON.")
    parser.add_argument("--brief", type=Path, default=ROOT/"inputs"/"brief.json")
    parser.add_argument("--output", type=Path, default=ROOT/"output")
    parser.add_argument("--dry-run", action="store_true", help="Geração offline, determinística e sem chamadas externas.")
    parser.add_argument("--validate", action="store_true", help="Executa o Quality Gate após a geração.")
    args = parser.parse_args()
    try: return run(args.brief, args.output, args.dry_run, args.validate)
    except BriefError as exc:
        print(f"ERRO DE BRIEF: {exc}", file=sys.stderr); return 2

if __name__ == "__main__": raise SystemExit(main())
