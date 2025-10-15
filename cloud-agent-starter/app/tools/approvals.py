import os, threading
from typing import List
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from app.tools.slack_ui import approval_blocks, post_info

from dotenv import load_dotenv
load_dotenv()

# NOTE: 为简化示例，我们复用了主进程的 Bolt app。真实项目请将审批与事件分发做成可等待的 Future/Queue。
from slack_bolt import App
from slack_bolt.context.async_context import AsyncBoltContext  # for typing

# 全局单例：在 app.main 初始化后已经创建
from slack_bolt import App as _App
from slack_bolt.adapter.socket_mode import SocketModeHandler as _Handler

# 简单的同步等待实现（生产用应换成存储+回调的稳妥做法）
_pending = {}

def require_approval(agent_input, title: str, items: List[str], cost_estimate: str = "$?") -> bool:
    """
    发送一条带“批准/拒绝”按钮的消息，并阻塞等待用户选择。
    注意：为演示方便使用了同步阻塞；生产场景请改为中断(Interrupt)+恢复的模式。
    """
    from slack_bolt import App
    from slack_bolt.adapter.socket_mode import SocketModeHandler
    import time

    app: App = App(token=os.environ.get("SLACK_BOT_TOKEN"))
    handler = SocketModeHandler(app, os.environ.get("SLACK_APP_TOKEN"))

    channel = agent_input.channel_id
    ts = agent_input.thread_ts

    result = {"approved": None}

    # 注册交互处理器
    @app.action("approve_action")
    def handle_approve(ack, body, client, logger):
        ack()
        result["approved"] = True
        client.chat_postMessage(channel=channel, thread_ts=ts, text="✅ 已批准")

    @app.action("reject_action")
    def handle_reject(ack, body, client, logger):
        ack()
        result["approved"] = False
        client.chat_postMessage(channel=channel, thread_ts=ts, text="❌ 已拒绝")

    # 发送卡片
    app.client.chat_postMessage(
        channel=channel,
        thread_ts=ts,
        text="需要你的批准",
        blocks=approval_blocks(title, items, cost_estimate),
    )

    # 启动一个临时 socket 监听（简化演示；生产用应与主 App 复用）
    t = threading.Thread(target=handler.start, daemon=True)
    t.start()

    # 简单等待（超时 5 分钟）
    for _ in range(5 * 60):
        if result["approved"] is not None:
            return bool(result["approved"])
        time.sleep(1)
    return False
