import ast
from hashlib import sha256
from dataclasses import replace
import os
import tokenize
from dataclasses import dataclass
from pathlib import Path

SKIP = {"node_modules", "venv", "__pycache__", "build", "dist", "site-packages"}


@dataclass
class Symbol:
    name: str
    file: str
    line: int
    end: int
    code: str
    calls: dict


def scan(root, cache=None):
    root = Path(root).resolve(strict=True)
    items, skipped = {}, []
    updated = {}
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in SKIP
                         and not (Path(folder) / d).is_symlink()
                         and not (Path(folder) / d).is_junction())
        for filename in sorted(files):
            if not filename.endswith(".py") or filename.startswith("."):
                continue
            path = Path(folder) / filename
            rel = path.relative_to(root).as_posix()
            try:
                if path.is_symlink() or path.stat().st_size > 500_000:
                    skipped.append(rel)
                    continue
                with tokenize.open(path) as f:
                    source = f.read()
                digest = sha256(source.encode()).digest()
                if cache is not None and rel in cache and cache[rel][0] == digest:
                    updated[rel] = cache[rel]
                    items.update(cache[rel][1])
                    continue
                tree = ast.parse(source)
            except (SyntaxError, UnicodeError, OSError, ValueError, RecursionError):
                skipped.append(rel)
                continue
            module = rel[:-3].replace("/", ".").removesuffix(".__init__")
            aliases = {}
            for node in tree.body:
                if isinstance(node, ast.ImportFrom):
                    base = node.module or ""
                    if node.level:
                        package = module.split(".")
                        up = node.level - int(filename == "__init__.py")
                        base = ".".join(filter(None, [*(package[:-up] if up else package), base]))
                    for a in node.names:
                        aliases[a.asname or a.name] = f"{base}.{a.name}"
                elif isinstance(node, ast.Import):
                    for a in node.names:
                        aliases[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
            lines = source.splitlines()
            definitions = [(node, "") for node in tree.body]
            for cls in tree.body:
                if isinstance(cls, ast.ClassDef):
                    definitions.extend((method, cls.name + ".") for method in cls.body
                                       if isinstance(method, (ast.FunctionDef, ast.AsyncFunctionDef)))
            parsed = {}
            for node, owner in definitions:
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    continue
                name = f"{module}.{owner}{node.name}"
                calls = {}
                for call in (() if isinstance(node, ast.ClassDef) else ast.walk(node)):
                    if not isinstance(call, ast.Call):
                        continue
                    first, dot, rest = ast.unparse(call.func).partition(".")
                    target = aliases.get(first, f"{module}.{first}") + dot + rest
                    if owner and first in {"self", "cls"} and dot:
                        target = f"{module}.{owner}{rest}"
                    calls.setdefault(target, call.lineno)
                parsed[name] = Symbol(name, rel, node.lineno, node.end_lineno,
                                     "\n".join(lines[node.lineno-1:node.end_lineno]), calls)
            updated[rel] = digest, parsed
            items.update(parsed)
    if cache is not None:
        cache.clear()
        cache.update(updated)
    # Keep unresolved edges in the cache so a newly added file can satisfy them.
    def resolve(target):
        return target if target in items else "src." + target
    return {name: replace(item, calls={resolve(k):v for k,v in item.calls.items()
                                       if resolve(k) in items})
            for name,item in items.items()}, skipped
