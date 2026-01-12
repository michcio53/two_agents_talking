from message import Message
from conversation_manager import ConversationManager
from typing import Any
from litellm import completion
import json
from uuid import uuid4

from tool_runner import ToolRunner, TOOL_SPECS


def new_id() -> str:
    return str(uuid4())


class Agent:
    def __init__(self, agent_id: str, system_prompt: str, model: str):
        self.agent_id = agent_id
        self.system_prompt = system_prompt
        self.model = model

    # build messages for litellm like format
    def build_message(self, view: list[Message]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = [{"role": "system", "content": self.system_prompt}]
        for message in view:
            if message.role in {"user", "system", "assistant"}:
                out.append({"role": message.role, "content": message.content})
        return out

    def _normalize_tool_calls(self, tool_calls: Any) -> list[dict[str, Any]]:
        # The model may return "tool calls" in slightly different shapes depending on the
        # client/library (LiteLLM/OpenAI). Sometimes each call is a dict, sometimes it's
        # an object with attributes. This function normalizes them into a consistent list:
        #   [{"id": str, "name": str, "arguments": str}, ...]
        if not tool_calls:
            return []

        out: list[dict[str, Any]] = []
        for call in tool_calls:
            # Support both representations:
            # - dict: {"id": "...", "function": {"name": "...", "arguments": "..."}}
            # - object: call.id + call.function.name + call.function.arguments
            if isinstance(call, dict):
                call_id = call.get("id") or call.get("tool_call_id") or f"call_{new_id()}"
                fn = call.get("function") or {}
                name = fn.get("name")
                arguments = fn.get("arguments") or "{}"
            else:
                call_id = getattr(call, "id", None) or f"call_{new_id()}"
                fn = getattr(call, "function", None)
                name = getattr(fn, "name", None)
                arguments = getattr(fn, "arguments", None) or "{}"

            # If the model didn't provide a valid function name, we can't execute anything,
            # so we skip that entry. We still generate a fallback id when missing because
            # tool results must reference a tool_call_id later in the request.
            if name:
                out.append({"id": call_id, "name": name, "arguments": arguments})

        return out

    def act(self, conversation: ConversationManager, tools: ToolRunner) -> str:
        history = conversation.get_messages()

        messages = self.build_message(history)

        response = completion(
            model=self.model,
            messages=messages,
            tools=TOOL_SPECS,
            tool_choice="auto",
        )

        msg = response.choices[0].message
        tool_calls = self._normalize_tool_calls(getattr(msg, "tool_calls", None))

        if not tool_calls:
            return msg.content

        tool_calls_payload: list[dict[str, Any]] = []
        for call in tool_calls:
            tool_calls_payload.append(
                {
                    "id": call["id"] or f"call_{new_id()}",
                    "type": "function",
                    "function": {"name": call["name"], "arguments": call["arguments"]},
                }
            )

        assistant_tool_call_message: dict[str, Any] = {
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": tool_calls_payload,
        }

        messages = [*messages, assistant_tool_call_message]

        for call in assistant_tool_call_message["tool_calls"]:
            fn = call["function"]
            tool_name = fn["name"]
            raw_args = fn.get("arguments", "{}")
            tool_call_id = call["id"]

            try:
                args = (
                    json.loads(raw_args)
                    if isinstance(raw_args, str)
                    else (raw_args or {})
                )
            except json.JSONDecodeError:
                args = {}

            conversation.publish(
                Message(
                    id=new_id(),
                    role="tool_call",
                    sender=self.agent_id,
                    recipient="all",
                    content=f"{tool_name}({args})",
                    meta={"tool_name": tool_name},
                )
            )

            payload = tools.run(tool_name, args)

            conversation.publish(
                Message(
                    id=new_id(),
                    role="tool_result",
                    sender=f"tool_{tool_name} invoked by agent {self.agent_id}",
                    recipient="all",
                    content=payload,
                    meta={"tool_name": tool_name},
                )
            )

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call_id,
                    "name": tool_name,
                    "content": payload,
                }
            )

        response = completion(
            model=self.model,
            messages=messages,
            tools=TOOL_SPECS,
            tool_choice="none",
        )

        return response.choices[0].message.content
