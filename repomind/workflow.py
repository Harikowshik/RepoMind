"""Source selection, dependency analysis and cited review."""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .explore import impact
from .gemini import answer, citation_status, context


class State(TypedDict, total=False):
    question: str
    names: list
    evidence: str
    summary: str
    response: str
    citations: str
    online: bool


def review(project, question, names, online=False):
    items = project.items

    def retrieve(state):
        return {"evidence":context(items,state["names"])}

    def dependencies(state):
        notes = []
        for i,name in enumerate(state["names"],1):
            symbol = items[name]
            callers = [x["name"] for x in impact(items,name) if x["depth"]==1]
            notes.append(f"[{i}] {name} · {symbol.file}:{symbol.line}\n"
                         f"Calls: {', '.join(symbol.calls) or 'none resolved'}\n"
                         f"Called by: {', '.join(callers[:6]) or 'none resolved'}")
        return {"summary":"\n\n".join(notes)}

    def explain(state):
        if not state["online"]:
            return {"response":state["summary"]}
        return {"response":answer(state["question"],state["evidence"])}

    def verify(state):
        return {"citations":citation_status(state["response"],len(state["names"]))}

    graph = StateGraph(State)
    graph.add_sequence([retrieve,dependencies,explain,verify])
    graph.add_edge(START,"retrieve")
    graph.add_edge("verify",END)
    result = graph.compile().invoke(dict(question=question,names=names,online=online))
    return {k:result[k] for k in ("response","citations","summary")}
