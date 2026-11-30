from typing import TypedDict, List
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, END
from src.models import AuditReport, CodeNode

load_dotenv()


class AuditState(TypedDict):
    changed_file: str
    change_description: str
    changed_code: str
    impacted_nodes: List[CodeNode]
    diff_analysis: str
    final_report: AuditReport


def _get_llm():
    primary = ChatGoogleGenerativeAI(
        model="gemini-3.8-flash",
        temperature=0.1,
        max_retries=3,
    )
    fallback = ChatGoogleGenerativeAI(
        model="gemini-3.8-flash-lite",
        temperature=0.1,
        max_retries=2,
    )
    return primary.with_fallbacks([fallback])




def analyze_change_node(state: AuditState) -> dict:
    """Node 1: Understand what changed in the target file (signatures, return types, logic)."""
    llm = _get_llm()
    prompt = f"""You are a Senior Staff Software Engineer.
Analyze the modified file '{state['changed_file']}' and the developer's change note.

Developer Change Note:
{state['change_description']}

Modified File Content:
<modified_code>
{state['changed_code'][:6000]}
</modified_code>

Summarize concisely:
1. Any function signature, parameter, or return-type changes.
2. Any potential security or edge-case issues in this file."""

    response = llm.invoke(prompt)
    return {"diff_analysis": response.content}


def audit_impact_node(state: AuditState) -> dict:
    """Node 2: Audit only the BFS-selected dependent files and emit structured Pydantic report."""
    llm = _get_llm().with_structured_output(AuditReport)

    if not state["impacted_nodes"]:
        dependents_context = "No other files in the repository import or depend on this file."
    else:
        chunks = []
        for node in state["impacted_nodes"]:
            chunks.append(f"--- FILE: {node.file_path} ---\n{node.content[:4000]}")
        dependents_context = "\n\n".join(chunks)

    prompt = f"""You are an Autonomous PR Dependency & Security Auditor.
A developer modified '{state['changed_file']}'.

=== STEP 1 CHANGE ANALYSIS ===
{state['diff_analysis']}

=== DEPENDENT FILES IN BLAST RADIUS (TOPOLOGICALLY ORDERED) ===
{dependents_context}

Carefully inspect whether the changes in '{state['changed_file']}' will break any function calls,
imports, data contracts, or logic in the dependent files above.
Return a strict structured AuditReport."""

    report = llm.invoke(prompt)
    return {"final_report": report}


def run_ai_audit(
    changed_file: str,
    change_description: str,
    changed_node: CodeNode,
    impacted_nodes: List[CodeNode],
) -> AuditReport:
    """Execute the LangGraph pipeline."""
    workflow = StateGraph(AuditState)
    workflow.add_node("analyze_change", analyze_change_node)
    workflow.add_node("audit_impact", audit_impact_node)

    workflow.set_entry_point("analyze_change")
    workflow.add_edge("analyze_change", "audit_impact")
    workflow.add_edge("audit_impact", END)

    app = workflow.compile()

    initial_state: AuditState = {
        "changed_file": changed_file,
        "change_description": change_description,
        "changed_code": changed_node.content,
        "impacted_nodes": impacted_nodes,
        "diff_analysis": "",
        "final_report": None,
    }

    result = app.invoke(initial_state)
    return result["final_report"]
