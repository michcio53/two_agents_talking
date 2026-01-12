import os
import json
from pathlib import Path
from litellm import completion

os.environ["OPENAI_API_KEY"] = (
    "YOUR_OPENAI_API_KEY"
)


class Message:
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content
        self.tool_calls: list[dict] = []


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "create_file",
            "description": "Create a file with the given content",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {"type": "string"},
                    "file_name": {"type": "string"},
                },
                "required": ["content", "file_name"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read a file with the given name",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_name": {"type": "string"},
                },
                "required": ["file_name"],
            },
        }
    },
    {
        "type": "function",
        "function": {
            "name": "find_file",
            "description": "Find a file with the given name",
            "parameters": {
                "type": "object",
                "properties": {
                    "file_name": {"type": "string"},
                },
                "required": ["file_name"],
            },
        }
    }
]

class FileAgent:
    def __init__(self, initial_prompt: str):
        self.initial_prompt = initial_prompt
        self.messages = []
        
    
    def call(self):
        while True:
            response = completion(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": self.initial_prompt},
                    *self.messages,
                ],
                tools=TOOLS,
                tool_choice="auto",
            )

            self.messages.append(response.choices[0].message)
            if response.choices[0].message.content:
                print(f"Response: {response.choices[0].message.content}")
                break

            assistant_message = response.choices[0].message
            tool_calls = assistant_message.tool_calls

            if not tool_calls:
                return assistant_message.content

            for tool_call in tool_calls:
                function_name = tool_call.function.name
                args = tool_call.function.arguments
                if isinstance(args, str):
                    try:
                        args = json.loads(args)
                    except json.JSONDecodeError:
                        args = {}
                if function_name == "create_file":
                    print(f"Creating file: {args.get('file_name')}")
                    self._create_a_file(args.get("content"), args.get("file_name"))
                elif function_name == "read_file":
                    print(f"Reading file: {args.get('file_name')}")
                    self._read_a_file(args.get("file_name"))
                elif function_name == "find_file":
                    print(f"Finding file: {args.get('file_name')}")
                    self._find_a_file(args.get("file_name"))

            return assistant_message.content

    def _create_a_file(self, content: str, file_name: str) -> str:
        with open(file_name, "w", encoding="utf-8") as file:
            file.write(content)
        return file_name

    def _read_a_file(self, file_name: str) -> str:
        with open(file_name, "r", encoding="utf-8") as file:
            return file.read()
    
    def _find_a_file(self, file_name: str) -> str | None:
        requested = Path(file_name)
        if requested.is_absolute():
            return None
        if requested.parts != (requested.name,):
            return None

        cwd = Path.cwd().resolve()
        for root, _dirs, files in os.walk(cwd):
            if requested.name in files:
                return str(Path(root) / requested.name)
        return None

agent = FileAgent("You are a file agent. You can create files with the given content. Create a file called 'hello.txt' and write 'Hello, world!' to it.")
print(agent.call())