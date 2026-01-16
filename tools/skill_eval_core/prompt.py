from __future__ import annotations

from .suite import OutputSpec


def build_prompt(*, skill: str, output: OutputSpec, diagram_type: str, case_prompt: str) -> str:
    lines: list[str] = []
    lines.append(f"You are using the {skill} skill.")
    lines.append("Follow the skill instructions.")
    lines.append("")
    lines.append(f"- Case type: {diagram_type}")
    lines.append("- Do not run commands or modify files.")
    lines.append("- Forbidden: explanations, multiple alternatives, URLs, or any output outside the required format.")

    if output.type == "fenced_codeblock":
        lang = output.lang
        lines.append(
            f"- Output format: return exactly ONE fenced code block labeled `{lang}` and nothing else."
        )
        if output.require_contains:
            req = ", ".join([f"`{x}`" for x in output.require_contains if x])
            lines.append(f"- The code block must contain: {req}.")
    else:
        lines.append(f"- Output format: {output.type} (unsupported by this runner).")

    lines.append("")
    lines.append("Task:")
    lines.append(case_prompt.strip())
    lines.append("")
    return "\n".join(lines)

