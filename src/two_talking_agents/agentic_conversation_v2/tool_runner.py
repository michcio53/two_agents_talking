import json
import requests

TOOL_SPECS = [
    {
        "type": "function",
        "function": {
            "name": "add",
            "description": "Add two numbers a and b.",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "fetch_top_stories",
            "description": "Fetch the top stories from Hacker News",
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of top stories to fetch (default: 10)",
                    }
                },
                "required": [],
            },
        },
    },
]


class ToolRunner:
    def __init__(self) -> None:
        self.tools = {
            "add": self._add,
            "fetch_top_stories": self.fetch_top_stories,
        }

    def run(self, tool: str, args: dict) -> str:
        if tool not in self.tools:
            return json.dumps({"error": f"Unknown tool {tool}"})

        try:
            result = self.tools[tool](args)

            if isinstance(result, str):
                return result

            return json.dumps(result)
        except (ValueError, TypeError, RuntimeError, requests.RequestException) as e:
            return json.dumps({"error": f"Error running tool {tool}: {e}"})

    # dummy tools
    def _add(self, args: dict) -> dict:
        a = float(args["a"])
        b = float(args["b"])
        return {"result": a + b}

    def fetch_top_stories(self, args: dict) -> dict:
        limit_raw = args.get("limit", 10)
        try:
            limit = int(limit_raw)
        except (TypeError, ValueError):
            limit = 10

        top_story_ids = requests.get(
            "https://hacker-news.firebaseio.com/v0/topstories.json", timeout=10
        ).json()
        stories: list[dict] = []
        for story_id in top_story_ids[:limit]:
            story = requests.get(
                f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json",
                timeout=10,
            ).json()
            if not isinstance(story, dict):
                continue

            hn_url = f"https://news.ycombinator.com/item?id={story_id}"
            stories.append(
                {
                    "id": story_id,
                    "title": story.get("title"),
                    "url": story.get("url") or hn_url,
                    "score": story.get("score"),
                    "by": story.get("by"),
                    "type": story.get("type"),
                }
            )

        return {"stories": stories}
