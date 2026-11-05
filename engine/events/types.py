"""Execution Event Types and Structured Payloads."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional


class ExecutionEventType(str, Enum):
  RUN_CREATED = "RUN_CREATED"
  RUN_STARTED = "RUN_STARTED"
  NODE_READY = "NODE_READY"
  NODE_STARTED = "NODE_STARTED"
  NODE_RETRYING = "NODE_RETRYING"
  NODE_COMPLETED = "NODE_COMPLETED"
  NODE_FAILED = "NODE_FAILED"
  NODE_SKIPPED = "NODE_SKIPPED"
  RUN_COMPLETED = "RUN_COMPLETED"
  RUN_FAILED = "RUN_FAILED"
  RUN_CANCELLED = "RUN_CANCELLED"
  RUN_TIMED_OUT = "RUN_TIMED_OUT"


@dataclass
class ExecutionEvent:
  """Structured event published during workflow execution."""

  run_id: str
  event_type: ExecutionEventType
  node_id: Optional[str] = None
  timestamp: str = field(
      default_factory=lambda: datetime.now(timezone.utc).isoformat()
  )
  payload: Dict[str, Any] = field(default_factory=dict)
