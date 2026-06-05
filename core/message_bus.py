import json
import time
from pathlib import Path

import config


class MessageBus:
    """File-based message bus. Each agent has a .jsonl inbox file.

    Protocol message types (from s16):
      - message:     general communication
      - result:      subagent final summary
      - shutdown_request / shutdown_response
      - plan_approval_request / plan_approval_response
    """

    def __init__(self, mailbox_dir: Path):
        self.mailbox_dir = Path(mailbox_dir)
        self.mailbox_dir.mkdir(parents=True, exist_ok=True)

    def send(self, from_agent: str, to_agent: str, content: str,
             msg_type: str = "message", metadata: dict | None = None) -> None:
        msg = {
            "from": from_agent,
            "to": to_agent,
            "content": content,
            "type": msg_type,
            "metadata": metadata or {},
            "ts": time.time(),
        }
        inbox = self.mailbox_dir / f"{to_agent}.jsonl"
        with open(inbox, "a") as f:
            f.write(json.dumps(msg) + "\n")
        if config.DEBUG_MODE:
            print(f"[DEBUG] msg_bus: {from_agent} -> {to_agent} [{msg_type}] ({len(content)} chars)")

    def read_inbox(self, agent: str) -> list[dict]:
        """Destructive read: returns all messages then deletes the file."""
        inbox = self.mailbox_dir / f"{agent}.jsonl"
        if not inbox.exists():
            return []
        lines = inbox.read_text().splitlines()
        msgs = [json.loads(line) for line in lines if line.strip()]
        inbox.unlink()
        if config.DEBUG_MODE and msgs:
            print(f"[DEBUG] msg_bus: {agent} read {len(msgs)} messages")
        return msgs

    def peek_inbox(self, agent: str) -> list[dict]:
        """Non-destructive read for checking message count."""
        inbox = self.mailbox_dir / f"{agent}.jsonl"
        if not inbox.exists():
            return []
        lines = inbox.read_text().splitlines()
        return [json.loads(line) for line in lines if line.strip()]
