"""Ground local explanations and optional model calls in the same visible evidence."""
import re
from .explore import tokens, impact

STOP = set("a an what why how this that the are do does is it in explain describe me project repository code of to for and please give can you tell about work works details detailed detail with from used where which".split())


def passages(text):
    text = re.sub(r"\x60\x60\x60.*?\x60\x60\x60","",text,flags=re.S)
    for part in re.split(r"\n\s*\n",text):
        clean = re.sub(r"\[?!\[.*?\]\(.*?\)\]?(?:\(.*?\))?","",part)
        clean = re.sub(r"\[([^\]]+)\]\([^)]+\)",r"\1",clean)
        clean = re.sub(r"[*#\x60]","",clean).strip()
        if len(clean)>35:
            yield clean[:850]


def explain(p, question):
    terms = set(tokens(question))-STOP
    broad = not terms or bool(terms & {"overview","architecture","summary","purpose","summarize","end","walkthrough"}) or terms=={"pipeline"}
    stack = bool(terms & {"libraries","dependencies","packages","requirements","stack","technologies"})
    docs = list(passages(p.overview["readme"]))
    matches = sorted((t for t in docs if terms.intersection(tokens(t))),
                     key=lambda t:len(terms.intersection(tokens(t))),reverse=True)
    excerpts = ([d for d in docs if len(d)>90][:2] if broad else matches[:2])
    purposes = {}
    for text in docs:
        file = re.search(r"File:\s*([\w.-]+\.py)",text)
        purpose = re.search(r"Purpose:\s*([^\r\n]+)",text)
        if file and purpose:
            purposes[file[1]] = purpose[1][:240]
    sources, parts, refs = [], [], []

    def cite(label, body, name=None):
        number = len(sources)+1
        sources.append(f"[{number}] {label}\n{body}")
        refs.append(dict(id=number,label=label,name=name))
        return f"[{number}]"

    if excerpts:
        quote = "\n\n".join(excerpts)
        parts.append("From the README "+cite("README",quote)+"\n"+quote)
    if broad or stack:
        libs = ", ".join(p.overview["libraries"]) or "No third-party imports identified"
        dependencies = ", ".join(p.overview["requirements"][:25])
        summary = f"I found {len(p.metadata)} Python files. External imports include {libs}."
        if dependencies:
            summary += f"\nDeclared dependencies include {dependencies}."
        parts.append("Project structure "+cite("Python imports and requirements",summary)+"\n"+summary)

    if broad:
        names = sorted(p.items,key=lambda n:len(p.items[n].calls),reverse=True)
        names = [n for n in names if not n.endswith(".__init__") and p.items[n].calls][:4] or names[:3]
        names.sort(key=lambda n:(p.items[n].file,p.items[n].line))
    else:
        query = " ".join(sorted(terms))
        names = p.search(query) if query else []
        names = [n for n in names if terms.intersection(tokens(n+" "+p.items[n].code))]
        def relevance(n):
            file = p.items[n].file.split("/")[-1]
            return (n.split(".")[-1].casefold()==query,
                    len(terms.intersection(tokens(file))),not n.endswith(".__init__"),
                    bool(p.items[n].calls),len(terms.intersection(tokens(n.split(".")[-1]))))
        names.sort(key=relevance,reverse=True)
        names = names[:3]
    for n in names:
        s = p.items[n]
        calls = sorted((line,target) for target,lines in s.sites.items() for line in lines)
        callers = [x for x in impact(p.items,n) if x["depth"]==1]
        def step(i,line,target):
            file = p.items[target].file.split("/")[-1]
            purpose = purposes.get(file,"") if not target.endswith(".clear") else ""
            return f"{i}. {target} (line {line})" + ("\n   README: "+purpose if purpose else "")
        flow = "\n".join(step(i,line,target) for i,(line,target) in enumerate(calls[:24],1))
        incoming = ", ".join(x["name"] for x in callers[:6])
        label = f"{s.file}:{s.line}"
        source = cite(label,s.code[:1500]+"\nResolved calls:\n"+flow+"\nCalled by: "+incoming,n)
        description = [f"{n} {source}"]
        doc = re.search(r'^\s*(?:"""|\'\'\')(.+?)(?:"""|\'\'\')',s.code,re.S|re.M)
        if doc:
            description.append(" ".join(doc[1].split())[:450])
        if incoming:
            description.append("Called by: "+incoming)
        if flow:
            description.append("Calls in source order\n"+flow)
        elif not doc:
            description.append("\n".join(s.code.splitlines()[:6])[:500])
        parts.append("\n".join(description))
    if not parts:
        parts.append("I couldn't locate evidence for that question. Try a function name, a package, or a term from the README.")
    return dict(response="\n\n".join(parts),evidence="\n\n".join(sources),sources=refs)
