class Agent:
    name: str
    model: str
    system_prompt: str
    def __init__(self, name: str, model: str, system_prompt: str):
        self.name = name
        self.model = model
        self.system_prompt = system_prompt

