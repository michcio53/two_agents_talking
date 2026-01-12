import os
from dataclasses import dataclass

from litellm import completion

from agent import Agent

os.environ["OPENAI_API_KEY"] = (
    "YOUR_OPENAI_API_KEY"
)

STOP_PHRASE = "You won"

@dataclass(frozen=True, slots=True)
class InternalMessage:
    message: str
    agent_name: str


def _build_messages_for_agent(*, agent: Agent, conversation: list[InternalMessage]) -> list[dict]:
    messages: list[dict] = [{"role": "system", "content": agent.system_prompt}]
    for msg in conversation:
        role = "assistant" if msg.agent_name == agent.name else "user"
        messages.append({"role": role, "content": msg.message})
    return messages


def _run_turn(*, agent: Agent, conversation: list[InternalMessage]) -> bool:
    response = completion(
        model=agent.model,
        messages=_build_messages_for_agent(agent=agent, conversation=conversation),
    )
    reply = response.choices[0].message.content
    conversation.append(InternalMessage(message=reply, agent_name=agent.name))
    print(f"{agent.name}: {reply}")
    return STOP_PHRASE in reply


def main():
    conversation: list[InternalMessage] = []
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError("Missing OPENAI_API_KEY in environment.")

    conversation.append(
        InternalMessage(
            message="Hello I am the moderator. I am going to start the conversation. You are both agents and you are going to continue the conversation. You are both supporters of different political parties. Continue the conversation with the other agent and try to get them to agree with you. You have to take side on this topic. Don't make a big speech, just ask questions and get them to agree with you. Make only two sentences max.",
            agent_name="Moderator",
        )
    )

    print("Moderator: ", conversation[-1].message)
    
    agent1 = Agent(
        name="Agent 1",
        model="gpt-4o",
        system_prompt="You are a Trump supporter. Continue the conversation with the other agent and try to get them to agree with you. You have to take side on this topic.",
    )
    agent2 = Agent(
        name="Agent 2",
        model="gpt-4o",
        system_prompt=f"You are a Biden supporter. Continue the conversation with the other agent and try to get them to agree with you. Be very easy to convince. If you are convinced, say '{STOP_PHRASE}'.",
    )
    
    while True:
        if _run_turn(agent=agent1, conversation=conversation):
            break
        if _run_turn(agent=agent2, conversation=conversation):
            break



if __name__ == "__main__":
    main()
