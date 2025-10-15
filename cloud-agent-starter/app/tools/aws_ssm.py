import os, time, json, logging
from typing import List, Dict, Any
import boto3

logger = logging.getLogger("agent")

REGION = os.environ.get("AWS_REGION") or "us-east-1"

def run_shell_commands(instance_id: str, commands: List[str]) -> Dict[str, Any]:
    """
    Use AWS Systems Manager Run Command to execute shell commands on the instance.
    Requires the instance to have SSM agent and proper IAM roles.
    """
    ssm = boto3.client("ssm", region_name=REGION)
    resp = ssm.send_command(
        InstanceIds=[instance_id],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": commands},
    )
    cmd_id = resp["Command"]["CommandId"]

    # poll until finished (simple)
    for _ in range(60):
        time.sleep(2)
        result = ssm.list_command_invocations(CommandId=cmd_id, Details=True)
        inv = (result.get("CommandInvocations") or [None])[0]
        if not inv:
            continue
        status = inv.get("Status")
        if status in ("Success", "Cancelled", "TimedOut", "Failed"):
            return {"status": status, "invocation": inv}
    return {"status": "Unknown", "command_id": cmd_id}
