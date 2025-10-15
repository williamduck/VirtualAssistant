import os, time, json, logging
from typing import TypedDict, Optional, List, Literal

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from pydantic import BaseModel, Field
from app.tools.approvals import require_approval
from app.tools.aws_ssm import run_shell_commands
from app.tools.slack_ui import post_info

logger = logging.getLogger("agent")

class AgentInput(BaseModel):
    user_id: str
    channel_id: str
    text: str
    thread_ts: Optional[str] = None

class AgentState(TypedDict):
    input: AgentInput
    plan: List[str]
    actions_done: List[str]
    summary: str

APPROVAL_REQUIRED = os.environ.get("REQUIRE_HUMAN_APPROVAL", "true").lower() == "true"
AWS_INSTANCE_ID = os.environ.get("AGENT_INSTANCE_ID")
AWS_REGION = os.environ.get("AWS_REGION")

def planner(state: AgentState) -> AgentState:
    goal = state["input"].text
    # naive planning demo
    plan = [
        f"分析任务：{goal}",
        "如涉及安装/花费，先走审批",
        "在 EC2 上以 SSM 执行命令",
        "生成总结并回报 Slack",
    ]
    state["plan"] = plan
    return state

def executor(state: AgentState) -> AgentState:
    actions = []
    # Example: harmless command demo (list home dir / uptime)
    cmds = ["uname -a", "uptime", "whoami"]
    if APPROVAL_REQUIRED:
        approved = require_approval(state["input"], title="执行命令", items=cmds, cost_estimate="$0")
        if not approved:
            actions.append("用户拒绝本次执行")
            state["actions_done"] = actions
            return state

    if not AWS_INSTANCE_ID:
        actions.append("未配置 AGENT_INSTANCE_ID，跳过远程执行")
    else:
        out = run_shell_commands(AWS_INSTANCE_ID, cmds)
        actions.append(f"SSM 执行完成：{out.get('status')}")

    state["actions_done"] = actions
    return state

def summarizer(state: AgentState) -> AgentState:
    # 这里简单拼接；实际可调用 LLM 生成
    plan = "\n".join(state.get("plan", []))
    done = "\n".join(state.get("actions_done", []))
    summary = f"**计划**\n{plan}\n\n**执行**\n{done}"
    state["summary"] = summary
    return state

def build_graph():
    # checkpointer: in-memory (demo). 可换 sqlite/postgres 实现持久化
    checkpointer = MemorySaver()

    builder = StateGraph(AgentState)
    builder.add_node("planner", planner)
    builder.add_node("executor", executor)
    builder.add_node("summarizer", summarizer)

    builder.add_edge(START, "planner")
    builder.add_edge("planner", "executor")
    builder.add_edge("executor", "summarizer")
    builder.add_edge("summarizer", END)

    return builder.compile(checkpointer=checkpointer)
