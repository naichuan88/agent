from __future__ import annotations

from typing import Any, Callable, Protocol


class AgentBusPort(Protocol):
    def publish(self, topic: str, event: dict[str, Any]) -> None:
        ...

    def subscribe(
        self, topic: str, handler: Callable[[dict[str, Any]], None]
    ) -> Callable[[], None]:
        ...

    def request(self, target: str, message: dict[str, Any]) -> dict[str, Any]:
        ...
