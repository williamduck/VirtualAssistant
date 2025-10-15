import os, logging, json
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from app.graph import build_graph, AgentInput
from app.tools.slack_ui import post_info

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agent")

# Slack App (Socket Mode)
SLACK_BOT_TOKEN = os.environ.get("SLACK_BOT_TOKEN")
SLACK_APP_TOKEN = os.environ.get("SLACK_APP_TOKEN")

if not SLACK_BOT_TOKEN or not SLACK_APP_TOKEN:
    raise SystemExit("Please set SLACK_BOT_TOKEN and SLACK_APP_TOKEN in .env")

app = App(token=SLACK_BOT_TOKEN)
graph = build_graph()

@app.event("app_mention")
def on_mention_events(body, say, event, client, logger):
    text = event.get("text", "")
    user = event.get("user")
    channel = event.get("channel")

    # Strip the bot mention
    tokens = text.split(">")
    user_text = tokens[-1].strip() if tokens else text

    post_info(client, channel, f"🧠 收到指令：`{user_text}`，开始规划…")

    # Run the agent graph (thread_id = slack thread timestamp)
    thread_ts = event.get("ts")
    state = graph.invoke(AgentInput(user_id=user, channel_id=channel, text=user_text, thread_ts=thread_ts))
    say(text=f"✅ 任务完成：{state.get('summary','(无)')}", thread_ts=thread_ts)

@app.command("/goal")
def on_goal(ack, respond, command, client, logger):
    ack()
    text = command.get("text", "").strip()
    channel = command.get("channel_id")
    user = command.get("user_id")
    post_info(client, channel, f"🎯 新目标：{text or '(未填写)'}")
    state = graph.invoke(AgentInput(user_id=user, channel_id=channel, text=text, thread_ts=None))
    respond(f"✅ 目标已处理：{state.get('summary','(无)')}")

def main():
    handler = SocketModeHandler(app, SLACK_APP_TOKEN)
    handler.start()

if __name__ == "__main__":
    main()
