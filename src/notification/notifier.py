"""The notifier the service depends on today."""


class ConsoleNotifier:
    def send(self, recipient: int, message: str) -> None:
        print(f"[notify] to technician {recipient}: {message}")
