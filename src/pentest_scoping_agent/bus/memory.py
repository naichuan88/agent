from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

from .base import AgentBusPort


class InMemoryAgentBus(AgentBusPort):
    def __init__(self) -> None:
        self._topic_handlers: dict[str, list[Callable[[dict[str, Any]], None]]] = (
            defaultdict(list)
        )
        self._request_handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}

    def publish(self, topic: str, event: dict[str, Any]) -> None:
        for handler in self._topic_handlers.get(topic, []):
            handler(event)

    def subscribe(
        self, topic: str, handler: Callable[[dict[str, Any]], None]
    ) -> Callable[[], None]:
        self._topic_handlers[topic].append(handler)

        def unsubscribe() -> None:
            self._topic_handlers[topic] = [
                h for h in self._topic_handlers[topic] if h is not handler
            ]

        return unsubscribe

    def register_request_handler(
        self, target: str, handler: Callable[[dict[str, Any]], dict[str, Any]]
    ) -> None:
        self._request_handlers[target] = handler

    def request(self, target: str, message: dict[str, Any]) -> dict[str, Any]:
        if target not in self._request_handlers:
            raise KeyError(f"No request handler registered for target: {target}")
        return self._request_handlers[target](message)
