"""Message transport: local asyncio queues or NATS (docker-compose).

No real IP, credentials, live OT traffic or power switching.
"""
import asyncio
import json
from dataclasses import dataclass, field
from typing import Any


@dataclass
class SignedMessage:
    sender: str
    recipient: str
    payload: dict[str, Any]
    signature: bytes = b""
    timestamp: float = 0.0


class LocalTransport:
    """In-process asyncio queue transport for single-machine testing."""

    def __init__(self) -> None:
        self._queues: dict[str, asyncio.Queue] = {}

    def register(self, agent_name: str) -> None:
        if agent_name not in self._queues:
            self._queues[agent_name] = asyncio.Queue()

    async def send(self, msg: SignedMessage) -> None:
        if msg.recipient not in self._queues:
            raise ValueError(f"Unknown recipient: {msg.recipient}")
        await self._queues[msg.recipient].put(msg)

    async def receive(self, agent_name: str, timeout: float | None = None) -> SignedMessage | None:
        try:
            if timeout is not None:
                return await asyncio.wait_for(
                    self._queues[agent_name].get(), timeout=timeout
                )
            return await self._queues[agent_name].get()
        except asyncio.TimeoutError:
            return None

    def queue_size(self, agent_name: str) -> int:
        return self._queues.get(agent_name, asyncio.Queue()).qsize()
