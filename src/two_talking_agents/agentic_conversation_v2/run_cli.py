from uuid import uuid4
from agent import Agent
from conversation_manager import ConversationManager
from message import Message
import os
from tool_runner import ToolRunner

os.environ["OPENAI_API_KEY"] = (
    "YOUR_OPENAI_API_KEY"
)


SAFE_WORD = "You won"

def new_id() -> str:
    return str(uuid4())

max_rounds = 10

def run_cli():
    manager = ConversationManager()
    tools = ToolRunner()

    agents = [
        Agent(
            agent_id="dominant",
            system_prompt=(
                "You are the dominant agent in a debate. "
                "First, call the tool fetch_top_stories (limit around 6-10) and pick exactly one Hacker News project/story to champion. "
                "Debate why your chosen project/story is the better project to build or use than the other agent's choice. "
                "Keep it punchy: ask questions, challenge assumptions, and push for agreement. "
                "Maximum two sentences per message. "
                "Output plain text only; do not prefix your messages with your name or any labels."
            ),
            model="gpt-4o",
        ),
        Agent(
            agent_id="submissive",
            system_prompt=(
                "You are the submissive agent in a debate. "
                "First, call the tool fetch_top_stories (limit around 6-10) and pick exactly one different Hacker News project/story to champion. "
                "Argue for your choice at first, but at some point you MUST concede to the dominant agent. "
                f"When you concede, you must output the safeword exactly: {SAFE_WORD} (exact text, no extra words, no punctuation) as the entire message. "
                "Maximum two sentences per message. "
                "Output plain text only; do not prefix your messages with your name or any labels."
            ),
            model="gpt-4o",
        ),
    ]

    manager.publish(
        Message(
            id=new_id(),
            role="system",
            sender="system",
            recipient="all",
            content=(
                "Hello, I am the moderator. "
                "You are two agents debating which Hacker News project/story is the best pick. "
                "At the start, each of you should use the tool fetch_top_stories to browse options and pick one story to champion (choose different ones). "
                "Then argue and ask short questions to persuade the other agent your pick is better. "
                f"The conversation ends when someone outputs the safeword exactly: {SAFE_WORD}. "
                "Maximum two sentences per message. "
                "Output plain text only; do not prefix your messages with any name or label."
            ),
        )
    )

    stopped = False

    for _ in range(max_rounds):
        for agent in agents:
            text = agent.act(manager, tools)

            manager.publish(Message(
                id=new_id(),
                role="assistant",
                sender=agent.agent_id,
                recipient="all",
                content=text,
            ))
            
            if SAFE_WORD in text.strip():
                manager.publish(Message(
                    id=new_id(),
                    role="system",
                    sender="system",
                    recipient="all",
                    content=f"Stopped: safe word produced by agent {agent.agent_id}",
                ))
                stopped = True
                break
        if stopped:
            break
    return manager

if __name__ == "__main__":
    run_cli()
