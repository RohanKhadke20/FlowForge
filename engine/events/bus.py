"""In-Memory Execution Event Bus & Broadcaster."""

import asyncio
from typing import Any, Callable, Dict, List, Optional, Set
from engine.events.types import ExecutionEvent


class EventBroadcaster:
  """Manages pub/sub event distribution to subscribers (e.g. WebSockets) and persistence hooks."""

  def __init__(self):
    self._subscribers: Dict[str, Set[asyncio.Queue]] = {}
    self._history: Dict[str, List[ExecutionEvent]] = {}
    self._persistence_hooks: List[Callable[[ExecutionEvent], Any]] = []

  def register_persistence_hook(self, hook: Callable[[ExecutionEvent], Any]):
    self._persistence_hooks.append(hook)

  def subscribe(self, run_id: str) -> asyncio.Queue:
    queue: asyncio.Queue = asyncio.Queue()
    self._subscribers.setdefault(run_id, set()).add(queue)

    # Immediately push existing history to new subscriber
    if run_id in self._history:
      for event in self._history[run_id]:
        queue.put_nowait(event)

    return queue

  def unsubscribe(self, run_id: str, queue: asyncio.Queue):
    if run_id in self._subscribers:
      self._subscribers[run_id].discard(queue)
      if not self._subscribers[run_id]:
        del self._subscribers[run_id]

  async def publish(self, event: ExecutionEvent):
    # Append to in-memory history
    self._history.setdefault(event.run_id, []).append(event)

    # Broadcast to active queues
    subscribers = self._subscribers.get(event.run_id, set())
    for queue in list(subscribers):
      try:
        queue.put_nowait(event)
      except asyncio.QueueFull:
        pass

    # Invoke persistence hooks
    for hook in self._persistence_hooks:
      try:
        res = hook(event)
        if asyncio.iscoroutine(res):
          await res
      except Exception:
        pass

  def get_history(self, run_id: str) -> List[ExecutionEvent]:
    return list(self._history.get(run_id, []))


default_event_bus = EventBroadcaster()


async def _sqlite_persistence_hook(event: ExecutionEvent):
  from engine.persistence.runs import RunRepository
  try:
    await RunRepository.record_event(
        run_id=event.run_id,
        event_type=event.event_type.value,
        node_id=event.node_id,
        payload=event.payload,
        timestamp=event.timestamp,
    )
  except Exception:
    pass

default_event_bus.register_persistence_hook(_sqlite_persistence_hook)
