"""Node Registry for FlowForge Execution Engine."""

from typing import Dict, List, Optional
from engine.nodes.base import BaseNode
from engine.nodes.builtin.start import StartNode
from engine.nodes.builtin.set_transform import SetTransformNode
from engine.nodes.builtin.condition import ConditionNode
from engine.nodes.builtin.merge import MergeNode
from engine.nodes.builtin.end import EndNode
from engine.nodes.builtin.script_nodes import PythonScriptNode, JavaScriptScriptNode
from engine.schemas.workflow import PortType


class NodeRegistry:
  """Central registry for registered node types and contracts."""

  def __init__(self):
    self._nodes: Dict[str, BaseNode] = {}
    self._register_defaults()

  def _register_defaults(self):
    self.register(StartNode())
    self.register(SetTransformNode())
    self.register(ConditionNode())
    self.register(MergeNode())
    self.register(EndNode())
    self.register(PythonScriptNode())
    self.register(JavaScriptScriptNode())

  def register(self, node: BaseNode):
    self._nodes[node.type_name] = node

  def get(self, type_name: str) -> Optional[BaseNode]:
    return self._nodes.get(type_name)

  def list_node_types(self) -> List[str]:
    return sorted(list(self._nodes.keys()))

  @staticmethod
  def is_type_compatible(source_type: PortType, target_type: PortType) -> bool:
    """Verifies typed compatibility between an output port and an input port."""
    if source_type == PortType.ANY or target_type == PortType.ANY:
      return True
    return source_type == target_type


# Global singleton instance
default_registry = NodeRegistry()
