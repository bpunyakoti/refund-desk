"""
LEARNER IMPLEMENTATION — Assignment OCT1 Refund Desk

Implement every function below. The auto-grader imports:
  import src.refund_ops

No API key is required. Do not call a live chat model from these functions.
Do not copy secrets from class demos into this repository.
"""
from __future__ import annotations

from typing import Any
from typing import TypedDict
from langgraph.graph import START, END, StateGraph
from pydantic import BaseModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage,SystemMessage,AIMessage
import json
from fastmcp import FastMCP
class RefundEstimate(BaseModel):  # replace with a pydantic BaseModel
    """amount: int, fee: float, net: float, note: str"""
    amount: int
    fee: float
    net: float
    note: str


def estimate_refund(amount: int) -> str:
    """
    Illustrative 2% processing fee.

    fee = round(amount * 0.02, 2)
    net = round(amount - fee, 2)

    Return exactly:
      "Original amount: INR {amount}, illustrative processing fee: INR {fee}, net amount: INR {net}"
    """
    fee = round(amount * 0.02, 2)
    net = round(amount - fee, 2)
    return f"Original amount: INR {amount}, illustrative processing fee: INR {fee}, net amount: INR {net}"
    #raise NotImplementedError("Implement estimate_refund")


def estimate_model(amount: int) -> RefundEstimate:
    """
    Return a RefundEstimate for amount.
    fee and net use the same rounding as estimate_refund.
    note must contain the word "hypothetical" (any casing is fine, but include the word).
    """
    fee = round(amount * 0.02, 2)
    net = round(amount - fee, 2)
    return RefundEstimate(
        amount=amount,
        fee=fee,
        net=net,
        note="This is a hypothetical 2% processing fee estimate."
    )
    #raise NotImplementedError("Implement estimate_model")


def build_conversation(question: str, answer: str, followup: str) -> list:
    """
    Return four LangChain messages, in this order:
      1. SystemMessage content exactly:
         "You are a helpful assistant that answers every question with a joke."
      2. HumanMessage content = question
      3. AIMessage content = answer
      4. HumanMessage content = followup
    """
    return [
    SystemMessage(content="You are a helpful assistant that answers every question with a joke."),
    HumanMessage(content=question),
    AIMessage(content=answer),
    HumanMessage(content=followup)
    ]
    #raise NotImplementedError("Implement build_conversation")


def refund_prompt(amount: int, reason: str) -> str:
    """
    Build a ChatPromptTemplate with:
      system: "You are a refund assistant. Explain that the fee is hypothetical."
      human:  "Amount: {amount}\\nReason: {reason}"

    Invoke it with amount and reason. Return one string that contains the
    rendered amount, the reason, and the word "hypothetical".
    """
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a refund assistant. Explain that the fee is hypothetical."),
        ("human", "Amount: {amount}\nReason: {reason}"),
    ])
    
    prompt_value = prompt.invoke({"amount": amount, "reason": reason})
    return prompt_value.to_string()
    #raise NotImplementedError("Implement refund_prompt")


def apply_tool_result(tool_name: str, args: dict, tool_call_id: str) -> Any:
    """
    Run a tool and wrap the result in a ToolMessage.

    tool_name "add": content is str(int(args["a"]) + int(args["b"]))
    tool_name "estimate_refund": content is estimate_refund(int(args["amount"]))
    any other name: raise KeyError

    Set tool_call_id on the ToolMessage.
    """
    #raise NotImplementedError("Implement apply_tool_result")

class FoodState(TypedDict, total=False):
    city: str
    question: str
    favorite_food: str


def prepare(state: FoodState) -> dict:
    city = state.get("city", "")
    return {"question": f"What is the favorite food of {city}?"}


def answer(state: FoodState) -> dict:
    city = state.get("city", "")
    food_map = {
        "Mumbai": "Vada Pav",
        "Delhi": "Chaat",
        "Mysore": "Mysore Pak",
    }
    return {"favorite_food": food_map.get(city, "Unknown")}

def build_food_graph():
    """
    Compiled LangGraph.

    State keys: city, question, favorite_food.
    prepare node sets question to "What is the favorite food of {city}?"
    answer node sets favorite_food:
      Mumbai -> Vada Pav
      Delhi -> Chaat
      Mysore -> Mysore Pak
      anything else -> Unknown

    START -> prepare -> answer -> END
    """
    graph = StateGraph(FoodState)

    graph.add_node("prepare", prepare)
    graph.add_node("answer", answer)

    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "answer")
    graph.add_edge("answer", END)

    return graph.compile()
    #raise NotImplementedError("Implement build_food_graph")


import operator
from typing import Annotated, Literal, TypedDict    
class SupportState(TypedDict):
    text: str
    priority: str
    response: str
    log: Annotated[list[str], operator.add]
def build_support_graph():
    

    """
    Compiled LangGraph with a list reducer on log.

    State keys: text, priority, response, log.
    log is Annotated[list[str], operator.add].

    classify: priority "urgent" if "urgent" is in text.lower(), else "normal".
    Return log item "Ticket classified as {priority}".
    Do not mutate state["log"] in place.

    conditional edge:
      "urgent" -> urgent support response
        "Ticket has been escalated to the urgent support team."
        log item "Ticket escalated to urgent support"
      "normal" -> normal support response
        "Thank you for contacting support. We will get back to you shortly."
        log item "Normal support provided"

    Callers pass log: [] on invoke.
    """
    def classify(state: SupportState) -> dict:
        priority = "urgent" if "urgent" in state["text"].lower() else "normal"
        return {
            "priority": priority,
            "log": [f"Ticket classified as {priority}"],
        }

    def urgent_support(state: SupportState) -> dict:
        return {
            "response": "Ticket has been escalated to the urgent support team.",
            "log": ["Ticket escalated to urgent support"],
        }

    def normal_support(state: SupportState) -> dict:
        return {
            "response": "Thank you for contacting support. We will get back to you shortly.",
            "log": ["Normal support provided"],
        }

    def route_by_priority(state: SupportState) -> Literal["urgent", "normal"]:
        return "urgent" if state["priority"] == "urgent" else "normal"

    graph = StateGraph(SupportState)

    graph.add_node("classify", classify)
    graph.add_node("urgent_support", urgent_support)
    graph.add_node("normal_support", normal_support)

    graph.add_edge(START, "classify")
    graph.add_conditional_edges(
        "classify",
        route_by_priority,
        {
            "urgent": "urgent_support",
            "normal": "normal_support",
        },
    )
    graph.add_edge("urgent_support", END)
    graph.add_edge("normal_support", END)

    return graph.compile()
    #raise NotImplementedError("Implement build_support_graph")

class ReviewState(TypedDict):
    draft: str
    attempts: int
    history: Annotated[list[str], operator.add]
    
def build_review_loop():
    """
    Compiled LangGraph review loop.

    State keys: draft, attempts, history.
    history is Annotated[list[str], operator.add].

    write node:
      attempt = attempts + 1 (missing attempts counts as 0)
      attempt 1 draft is exactly "LangGraph"
      later drafts are exactly:
        "LangGraph orchestrates stateful AI workflows with nodes, edges, and checkpointing."
      history item: "Draft attempt {attempt}"

    evaluate node appends history item "Quality check passed: {true/false}"
    where the check is len(draft.split()) >= 8.

    After evaluate:
      finish when the draft has at least 8 words, or attempts >= 3
      otherwise go back to write

    Callers pass draft="", attempts=0, history=[].
    """
    def write(state: ReviewState) -> dict:
        attempt = state.get("attempts", 0) + 1
        if attempt == 1:
            draft = "LangGraph"
        else:
            draft = (
                "LangGraph orchestrates stateful AI workflows with nodes, "
                "edges, and checkpointing."
            )
        return {
            "draft": draft,
            "attempts": attempt,
            "history": [f"Draft attempt {attempt}"],
        }

    def evaluate(state: ReviewState) -> dict:
        passed = len(state["draft"].split()) >= 8
        passed_str = "true" if passed else "false"
        return {
            "history": [f"Quality check passed: {passed_str}"],
        }

    def should_continue(state: ReviewState) -> Literal["end", "write"]:
        has_enough_words = len(state["draft"].split()) >= 8
        max_attempts_reached = state.get("attempts", 0) >= 3
        if has_enough_words or max_attempts_reached:
            return "end"
        return "write"

    graph = StateGraph(ReviewState)

    graph.add_node("write", write)
    graph.add_node("evaluate", evaluate)

    graph.add_edge(START, "write")
    graph.add_edge("write", "evaluate")
    graph.add_conditional_edges(
        "evaluate",
        should_continue,
        {
            "end": END,
            "write": "write",
        },
    )

    return graph.compile()
    #raise NotImplementedError("Implement build_review_loop")

from langgraph.types import interrupt
class RefundState(TypedDict):
    request_id: str
    amount: float | int
    reason: str
    decision: str
    status: str
    audit: Annotated[list[str], operator.add]

def build_refund_graph(checkpointer):
    """
    Compiled refund graph. Pass checkpointer to compile().

    State keys: request_id, amount, reason, decision, status, audit.
    audit is Annotated[list[str], operator.add]. Callers pass audit: [].

    validate_request:
      if amount <= 0: raise ValueError("Refund amount must be greater than 0")
      else audit item "Validation: amount {amount} is valid"

    Route after validate:
      amount < 1000 -> automatic_approval
      else -> manager_review

    automatic_approval:
      decision "approved"
      audit item "Automatic Approval: amount {amount} is approved"
      then execute_refund

    manager_review:
      human_response = interrupt({
        "question": "Do you approve this refund?",
        "request_id": state["request_id"],
        "amount": state["amount"],
        "reason": state["reason"],
      })
      decision "approved" only when human_response is a dict and
      human_response.get("manager") == "approved"; otherwise "rejected"
      audit item "Manager Review: amount {amount} , Approval is {human_response}"

    After manager review:
      approved -> execute_refund
      otherwise -> reject_refund

    execute_refund: status "completed",
      audit item "Execute Refund: amount {amount} is executed"
    reject_refund: status "rejected",
      audit item "Reject Refund: amount {amount} is rejected"

    Do not perform a non-idempotent side effect before interrupt().
    """
    def validate_request(state: RefundState) -> dict:
        amount = state["amount"]
        if amount <= 0:
            raise ValueError("Refund amount must be greater than 0")
        return {
            "audit": [f"Validation: amount {amount} is valid"],
        }

    def route_after_validate(
        state: RefundState,
    ) -> Literal["automatic_approval", "manager_review"]:
        return "automatic_approval" if state["amount"] < 1000 else "manager_review"

    def automatic_approval(state: RefundState) -> dict:
        amount = state["amount"]
        return {
            "decision": "approved",
            "audit": [f"Automatic Approval: amount {amount} is approved"],
        }

    def manager_review(state: RefundState) -> dict:
        human_response = interrupt({
            "question": "Do you approve this refund?",
            "request_id": state["request_id"],
            "amount": state["amount"],
            "reason": state["reason"],
        })
        if isinstance(human_response, dict) and human_response.get("manager") == "approved":
            decision = "approved"
        else:
            decision = "rejected"

        amount = state["amount"]
        return {
            "decision": decision,
            "audit": [f"Manager Review: amount {amount} , Approval is {human_response}"],
        }

    def route_after_manager_review(
        state: RefundState,
    ) -> Literal["execute_refund", "reject_refund"]:
        return "execute_refund" if state.get("decision") == "approved" else "reject_refund"

    def execute_refund(state: RefundState) -> dict:
        amount = state["amount"]
        return {
            "status": "completed",
            "audit": [f"Execute Refund: amount {amount} is executed"],
        }

    def reject_refund(state: RefundState) -> dict:
        amount = state["amount"]
        return {
            "status": "rejected",
            "audit": [f"Reject Refund: amount {amount} is rejected"],
        }

    graph = StateGraph(RefundState)

    graph.add_node("validate_request", validate_request)
    graph.add_node("automatic_approval", automatic_approval)
    graph.add_node("manager_review", manager_review)
    graph.add_node("execute_refund", execute_refund)
    graph.add_node("reject_refund", reject_refund)

    graph.add_edge(START, "validate_request")
    graph.add_conditional_edges(
        "validate_request",
        route_after_validate,
        {
            "automatic_approval": "automatic_approval",
            "manager_review": "manager_review",
        },
    )
    graph.add_edge("automatic_approval", "execute_refund")
    graph.add_conditional_edges(
        "manager_review",
        route_after_manager_review,
        {
            "execute_refund": "execute_refund",
            "reject_refund": "reject_refund",
        },
    )
    graph.add_edge("execute_refund", END)
    graph.add_edge("reject_refund", END)

    return graph.compile(checkpointer=checkpointer)
    #raise NotImplementedError("Implement build_refund_graph")

import sqlite3
from langgraph.checkpoint.sqlite import SqliteSaver
def make_sqlite_checkpointer(db_path: str):
    """
    Return a live SqliteSaver for db_path.
    Use sqlite3.connect(db_path, check_same_thread=False).
    Keep the connection open on the returned saver.
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)
    saver = SqliteSaver(conn)
    saver.setup()
    #raise NotImplementedError("Implement make_sqlite_checkpointer")


def build_mcp_server():
    """
    Return a FastMCP server named "Refund Desk" with:

    Tools
      add(a: int, b: int) -> int
      estimate_refund(amount: int) -> str   (same string as estimate_refund())
      Use @mcp.tool(name="estimate_refund") if the function cannot use that name.

    Resources
      resource://greeting -> "Hello from FastMCP Resources!"
      data://config -> JSON string with "theme": "dark" and features including "tools"

    Prompt
      ask_about_topic(topic: str) -> a string that contains topic
    """
    mcp = FastMCP("Refund Desk")

    # Tools
    @mcp.tool()
    def add(a: int, b: int) -> int:
        return a + b

    # Using name="estimate_refund" avoids shadowing the outer estimate_refund() function
    @mcp.tool(name="estimate_refund")
    def estimate_refund_tool(amount: int) -> str:
        return estimate_refund(amount)

    # Resources
    @mcp.resource("resource://greeting")
    def get_greeting() -> str:
        return "Hello from FastMCP Resources!"

    @mcp.resource("data://config")
    def get_config() -> str:
        return json.dumps({
            "theme": "dark",
            "features": ["tools", "resources", "prompts"],
        })

    # Prompt
    @mcp.prompt()
    def ask_about_topic(topic: str) -> str:
        return f"Please tell me more about {topic}."

    return mcp
    #raise NotImplementedError("Implement build_mcp_server")
