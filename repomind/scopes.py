"""Static name binding for nested functions, class fields and re-exports."""
import ast

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
DEFINITIONS = FUNCTIONS + (ast.ClassDef,)


def walk_scope(node):
    pending = list(reversed(node.body))
    while pending:
        child = pending.pop()
        yield child
        if not isinstance(child, DEFINITIONS + (ast.Lambda,)):
            pending.extend(reversed(list(ast.iter_child_nodes(child))))


def dotted(node):
    if isinstance(node,ast.Name):
        return node.id
    if isinstance(node,ast.Attribute):
        parent = dotted(node.value)
        if parent:
            return parent+"."+node.attr
    return ""


def expand(path, bindings, module):
    head, dot, suffix = path.partition(".")
    return bindings.get(head,module+"."+head)+dot+suffix


def constructors(body, bindings, module):
    """Keep direct constructor assignments, dropping ambiguous rebindings."""
    values = {}
    for node in body:
        if isinstance(node,ast.Assign):
            targets = node.targets
        elif isinstance(node,ast.AnnAssign):
            targets = [node.target]
        else:
            continue
        path = dotted(node.value.func) if isinstance(node.value,ast.Call) else ""
        for target in targets:
            key = dotted(target)
            if key:
                values.setdefault(key,set()).add(expand(path,bindings,module) if path else "")
    return {key:next(iter(options)) for key,options in values.items()
            if len(options)==1 and "" not in options}


def scopes(tree, module, imports):
    def visit(node, name, inherited, fields):
        body = list(walk_scope(node))
        children = [child for child in body if isinstance(child,DEFINITIONS)]
        bindings = inherited.copy()
        if isinstance(node,FUNCTIONS):
            for arg in node.args.posonlyargs+node.args.args+node.args.kwonlyargs:
                if arg.arg not in ("self","cls"):
                    bindings[arg.arg] = "<parameter>"
        prefix = module if node is tree else name
        bindings.update({child.name:prefix+"."+child.name for child in children})
        if isinstance(node,ast.ClassDef):
            bindings = dict(inherited,self=name,cls=name)
            fields = {}
            for method in children:
                if method.name=="__init__" and isinstance(method,FUNCTIONS):
                    fields.update({k:v for k,v in constructors(walk_scope(method),bindings,module).items()
                                   if k.startswith("self.")})
        instances = {**fields,**constructors(body,bindings,module)}
        calls = {}
        if not isinstance(node,ast.ClassDef):
            for call in body:
                if not isinstance(call,ast.Call):
                    continue
                path = dotted(call.func)
                if not path:
                    continue
                receiver,_,method = path.rpartition(".")
                target = (instances[receiver]+"."+method if receiver in instances
                          else expand(path,bindings,module))
                calls.setdefault(target,[]).append(call.lineno)
        yield node,name,calls
        for child in children:
            yield from visit(child,prefix+"."+child.name,bindings,fields)
    yield from visit(tree,module+".<module>",imports,{})


def resolve(target,items,exports):
    """Resolve the longest re-exported prefix, including any method suffix."""
    seen = set()
    while len(seen)<32 and target not in seen:
        seen.add(target)
        for candidate in (target,"src."+target):
            if candidate in items:
                return candidate
            prefix = candidate
            while prefix and prefix not in exports:
                prefix = prefix.rpartition(".")[0]
            if prefix:
                target = exports[prefix]+candidate[len(prefix):]
                break
        else:
            break
    return None
