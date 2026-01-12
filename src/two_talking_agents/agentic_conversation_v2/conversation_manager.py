from message import Message

class ConversationManager:
    def __init__(self):
        self._messages: list[Message] = []

    def publish(self, message: Message) -> None:
        self._messages.append(message)

        print(f"{message.role} | {message.sender}: {message.content}")
    
    def get_messages(self) -> list[Message]:
        return self._messages