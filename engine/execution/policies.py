"""Execution Policies: Failure, Retry, Timeout, and Concurrency."""

from dataclasses import dataclass, field
from enum import Enum
from typing import Set


class FailurePolicy(str, Enum):
  """Policy determining behavior when a node execution fails."""

  FAIL_FAST = "fail_fast"  # Halt all running and queued nodes immediately
  STOP_DEPENDENT_BRANCHES = (
      "stop_dependent_branches"  # Cancel/skip downstream nodes; allow independent branches to finish
  )


@dataclass
class RetryPolicy:
  """Node retry configuration."""

  max_attempts: int = 1  # 1 means 1 attempt, 0 retries
  backoff_seconds: float = 0.05
  non_retryable_errors: Set[str] = field(
      default_factory=lambda: {"VALIDATION_ERROR", "CONFIG_ERROR", "TYPE_ERROR"}
  )


@dataclass
class TimeoutPolicy:
  """Workflow and node execution timeout configuration."""

  workflow_timeout_seconds: float = 60.0
  node_timeout_seconds: float = 10.0


@dataclass
class ExecutionConfig:
  """Comprehensive configuration for a workflow execution run."""

  max_concurrency: int = 4
  failure_policy: FailurePolicy = FailurePolicy.FAIL_FAST
  retry_policy: RetryPolicy = field(default_factory=RetryPolicy)
  timeout_policy: TimeoutPolicy = field(default_factory=TimeoutPolicy)
