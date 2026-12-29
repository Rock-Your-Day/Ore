#!/usr/bin/env python3
"""Turns llm/page.html into the text literal in llm/page.ore. The generated file is committed."""
t = open("llm/page.html", encoding="utf8").read()
e = t.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
open("llm/page.ore", "w", encoding="utf8").write(f'//@llm/page.ore\n// Made from page.html by tools/gen_page.py.\nconst PAGE: [u8]@static = "{e}";\n')
