import ast
from hashlib import sha256
from dataclasses import replace, field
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
    sites: dict = field(default_factory=dict)


def scoped_calls(node):
    """Walk executable statements without attributing nested bodies to the parent."""
    pending = list(node.body)
    while pending:
        current = pending.pop()
        if isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(current, ast.Call):
            yield current
        pending.extend(ast.iter_child_nodes(current))


def scan(root, cache=None, metadata=None):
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
            definitions.append((tree,""))
            widgets = []
            for node, owner in definitions:
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
                    continue
                script = node is tree
                name = f"{module}.<module>" if script else f"{module}.{owner}{node.name}"
                sites = {}
                for call in (() if isinstance(node, ast.ClassDef) else scoped_calls(node)):
                    if not isinstance(call.func,(ast.Name,ast.Attribute)):
                        continue
                    first, dot, rest = ast.unparse(call.func).partition(".")
                    target = aliases.get(first, f"{module}.{first}") + dot + rest
                    if owner and first in {"self", "cls"} and dot:
                        target = f"{module}.{owner}{rest}"
                    if target.startswith("streamlit."):
                        widgets.append((call.lineno, target, name))
                    sites.setdefault(target, []).append(call.lineno)
                start,end = (1,len(lines)) if script else (node.lineno,node.end_lineno)
                excerpt = lines[start-1:end]
                if script:
                    for child in tree.body:
                        if isinstance(child,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)):
                            for i in range(child.lineno-1,child.end_lineno):
                                excerpt[i] = ""
                parsed[name] = Symbol(name,rel,start,end,"\n".join(excerpt),{},sites)
            imports = sorted({a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n,ast.Import)
                              for a in n.names} | {n.module.split(".")[0] for n in ast.walk(tree)
                              if isinstance(n,ast.ImportFrom) and not n.level and n.module})
            updated[rel] = digest, parsed, dict(imports=imports, widgets=sorted(widgets))
            items.update(parsed)
    if metadata is not None:
        metadata.update({rel:entry[2] for rel,entry in updated.items()})
    if cache is not None:
        cache.clear()
        cache.update(updated)
    # Keep unresolved edges in the cache so a newly added file can satisfy them.
    def resolve(target):
        return target if target in items else "src." + target
    resolved = {}
    for name,item in items.items():
        sites = {}
        for target, locations in item.sites.items():
            key = resolve(target)
            if key in items:
                sites.setdefault(key,[]).extend(locations)
        for locations in sites.values():
            locations.sort()
        if name.endswith(".<module>") and not sites and not updated[item.file][2]["widgets"]:
            continue
        resolved[name] = replace(item, calls={k:v[0] for k,v in sites.items()},sites=sites)
    return resolved, skipped
