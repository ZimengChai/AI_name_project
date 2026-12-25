import asyncio
import uuid
from typing import Any, Dict, List, TypedDict

from langchain_deepseek import ChatDeepSeek
from langgraph.graph import END, StateGraph

import settings
from core.rag_service import retrieve_user_from_knowledge
from core.tools import check_com_domain
from schemas.name_schemas import NameIn, NameResultSchema


class WorkFlowState(TypedDict, total=False):
    user_id: int | str
    category: str
    surname: str
    gender: str
    length: str
    other: str
    exclude: List[str]
    result_count: int
    analysis_level: str
    final_output: Dict[str, Any]
    thread_id: str
    history_names: str
    feedback: str


llm = ChatDeepSeek(
    model="deepseek-chat",
    api_key=settings.DEEPSEEK_API_KEY,
    temperature=0.5,
)
structured_llm = llm.with_structured_output(NameResultSchema).with_retry(stop_after_attempt=3)


async def supervisor_node(state: WorkFlowState):
    return {}


def _exclude_text(state: WorkFlowState) -> str:
    exclude = state.get("exclude") or []
    return "、".join(exclude) if exclude else "无"


def _analysis_instruction(analysis_level: str | None) -> str:
    if analysis_level == "detailed":
        return "For each candidate, include five_elements, feng_shui, and deep_analysis with detailed analysis."
    return "For each candidate, include a concise reference and moral meaning."


def _memory_text(names: list[Any]) -> str:
    return "\n".join(f"[{item.name}] {item.moral}" for item in names)


async def human_naming_node(state: WorkFlowState):
    result_count = state.get("result_count") or 5
    prompt = f"""
You are a Chinese naming expert. Create {result_count} personal name candidates.
Surname: {state.get("surname", "")}
Gender preference: {state.get("gender", "不限")}
Length requirement: {state.get("length", "")}
Other requirements: {state.get("other", "")}
Excluded characters: {_exclude_text(state)}
{_analysis_instruction(state.get("analysis_level"))}
Prefer elegant, culturally grounded names inspired by classical Chinese literature.
"""
    response = await structured_llm.ainvoke(prompt)
    return {"final_output": response.model_dump(), "history_names": _memory_text(response.names)}


async def company_naming_node(state: WorkFlowState):
    result_count = state.get("result_count") or 5
    rag_context = retrieve_user_from_knowledge(state.get("user_id"), state.get("other"), k=2)

    feedback_instruction = ""
    if state.get("feedback") and state.get("history_names"):
        feedback_instruction = f"""
Previous candidates:
{state.get("history_names")}
User feedback:
{state.get("feedback")}
Revise according to the feedback instead of restarting randomly.
"""

    prompt = f"""
You are a senior brand naming consultant. Create {result_count} company or brand name candidates.
Business requirements: {state.get("other", "")}
Length requirement: {state.get("length", "")}
Excluded characters: {_exclude_text(state)}
Private knowledge base context:
{rag_context}
{feedback_instruction}
{_analysis_instruction(state.get("analysis_level"))}
For every candidate, provide a lowercase .com domain in the domain field.
"""
    response = await structured_llm.ainvoke(prompt)
    statuses = await asyncio.gather(*(check_com_domain(item.domain) for item in response.names))
    for item, status in zip(response.names, statuses):
        item.domain_status = status
    return {"final_output": response.model_dump(), "history_names": _memory_text(response.names)}


async def pet_naming_node(state: WorkFlowState):
    result_count = state.get("result_count") or 5
    prompt = f"""
You are a creative pet naming expert. Create {result_count} pet name candidates.
Pet traits and requirements: {state.get("other", "")}
Length requirement: {state.get("length", "")}
Excluded characters: {_exclude_text(state)}
{_analysis_instruction(state.get("analysis_level"))}
Names should be friendly, memorable, and vivid.
"""
    response = await structured_llm.ainvoke(prompt)
    return {"final_output": response.model_dump(), "history_names": _memory_text(response.names)}


def route_by_category(state: WorkFlowState):
    category_map = {
        "人名": "human_node",
        "企业名": "company_node",
        "宠物名": "pet_node",
    }
    return category_map.get(state.get("category"), "company_node")


workflow = StateGraph(WorkFlowState)
workflow.add_node("supervisor_node", supervisor_node)
workflow.add_node("human", human_naming_node)
workflow.add_node("company", company_naming_node)
workflow.add_node("pet", pet_naming_node)
workflow.set_entry_point("supervisor_node")
workflow.add_conditional_edges(
    "supervisor_node",
    route_by_category,
    {"human_node": "human", "company_node": "company", "pet_node": "pet"},
)
workflow.add_edge("human", END)
workflow.add_edge("company", END)
workflow.add_edge("pet", END)


naming_graph = None


async def get_naming_graph():
    global naming_graph
    if naming_graph is None:
        from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
        from psycopg_pool import AsyncConnectionPool

        pool = AsyncConnectionPool(settings.LANGGRAPH_DB_URI, max_size=10)
        await pool.open()
        memory = AsyncPostgresSaver(pool)
        naming_graph = workflow.compile(checkpointer=memory)
    return naming_graph


async def generate_naming(name_info: NameIn, user_id: int):
    state = {
        "user_id": user_id,
        "category": name_info.category,
        "surname": name_info.surname,
        "gender": name_info.gender,
        "length": name_info.length,
        "other": name_info.other,
        "exclude": name_info.exclude,
        "result_count": name_info.result_count,
        "analysis_level": name_info.analysis_level,
        "final_output": {},
    }
    graph = await get_naming_graph()
    final_state = await graph.ainvoke(state)
    return final_state["final_output"]


async def generate_naming_v2(name_info: NameIn, user_id: int):
    thread_id = str(uuid.uuid4())
    state = {
        "thread_id": thread_id,
        "user_id": user_id,
        "category": name_info.category,
        "surname": name_info.surname,
        "gender": name_info.gender,
        "length": name_info.length,
        "other": name_info.other,
        "exclude": name_info.exclude,
        "result_count": name_info.result_count,
        "analysis_level": name_info.analysis_level,
        "final_output": {},
    }
    config = {"configurable": {"thread_id": thread_id}}
    graph = await get_naming_graph()
    final_state = await graph.ainvoke(state, config)
    return {"thread_id": thread_id, "names": final_state["final_output"]}


async def feedback_name(name_info: Any, user_id: int, result_count: int = 5, analysis_level: str = "basic"):
    update_state = {
        "feedback": name_info.feedback,
        "category": name_info.category,
        "result_count": result_count,
        "analysis_level": analysis_level,
    }
    config = {"configurable": {"thread_id": name_info.thread_id}}
    graph = await get_naming_graph()
    final_state = await graph.ainvoke(update_state, config)
    return {"thread_id": name_info.thread_id, "data": final_state["final_output"]}
