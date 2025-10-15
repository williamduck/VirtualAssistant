from typing import List
from slack_bolt import App

def post_info(client, channel: str, text: str):
    client.chat_postMessage(channel=channel, text=text)

def approval_blocks(title: str, items: List[str], cost_estimate: str):
    fields = "\n".join([f"• `{x}`" for x in items])
    return [
        {"type": "section", "text": {"type": "mrkdwn", "text": f"*{title}*\n{fields}\n\n*预估开销：* {cost_estimate}"}},
        {"type": "actions", "elements": [
            {"type": "button", "text": {"type": "plain_text", "text": "✅ 批准"}, "style": "primary", "value": "approve", "action_id": "approve_action"},
            {"type": "button", "text": {"type": "plain_text", "text": "❌ 拒绝"}, "style": "danger", "value": "reject", "action_id": "reject_action"}
        ]}
    ]
