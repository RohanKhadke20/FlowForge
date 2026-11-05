"""Plugin manifest schemas and definitions."""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from engine.schemas.workflow import PortDefinition


class PluginRunnerType(str, Enum):
  NATIVE = "native"
  PYTHON = "python"
  JAVASCRIPT = "javascript"


class PluginManifest(BaseModel):
  """Declarative manifest describing a FlowForge node plugin."""

  id: str = Field(..., description="Unique reverse-DNS plugin identifier (e.g. flowforge.python-script)")
  name: str = Field(..., description="Human-readable node display name")
  version: str = Field(default="1.0.0", description="Semantic version string")
  node_type: str = Field(..., description="Canonical node type identifier in DAG")
  category: str = Field(default="custom", description="Palette category (e.g. flow, transform, scripting)")
  description: str = Field(default="", description="Description of the node functionality")
  runner: PluginRunnerType = Field(default=PluginRunnerType.NATIVE, description="Execution runner environment")
  inputs: List[PortDefinition] = Field(default_factory=list, description="Default input ports")
  outputs: List[PortDefinition] = Field(default_factory=list, description="Default output ports")
  default_config: Dict[str, Any] = Field(default_factory=dict, description="Default node configuration dictionary")
