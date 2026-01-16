---
name: plantuml-stdlib
description: Find PlantUML Standard Library (stdlib) modules and suggest `!include <...>` paths (C4-PlantUML, icons, macros, etc.).
---

# PlantUML Standard Library Skill

## When to use
- You want icons or official libraries (e.g. C4) in your diagram.
- You are not sure what to put in `!include <...>`.
- You want to confirm stdlib module names/paths.

## Search
- `python scripts/search_docs.py "<query>"`
  - If docs cache is missing, fetch it first: `python scripts/fetch_docs.py` (cache is local-only; not committed).

Query examples:
- `"stdlib c4"`
- `"%get_all_stdlib"`
- `"!include <"`
