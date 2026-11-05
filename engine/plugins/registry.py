"""Node plugin registry for registering, discovering, and loading FlowForge node handlers."""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Type
from engine.plugins.manifest import PluginManifest, PluginRunnerType
from engine.schemas.workflow import PortDefinition, PortType

logger = logging.getLogger("flowforge.plugins")


class PluginRegistry:
  """Central registry for FlowForge node plugins and dynamic task runners."""

  def __init__(self):
    self._manifests: Dict[str, PluginManifest] = {}
    self._handlers: Dict[str, Any] = {}

  def register_plugin(
      self,
      manifest: PluginManifest,
      handler_cls: Optional[Any] = None,
  ) -> None:
    """Registers a node plugin manifest and optional runtime handler class."""
    if not manifest.node_type or not manifest.node_type.strip():
      raise ValueError("Plugin manifest must define a valid node_type.")

    self._manifests[manifest.node_type] = manifest
    if handler_cls is not None:
      self._handlers[manifest.node_type] = handler_cls
    logger.info(f"Registered plugin '{manifest.id}' for node_type='{manifest.node_type}'")

  def unregister_plugin(self, node_type: str) -> None:
    """Removes a plugin from the registry."""
    self._manifests.pop(node_type, None)
    self._handlers.pop(node_type, None)

  def get_manifest(self, node_type: str) -> Optional[PluginManifest]:
    """Retrieves the manifest for a given node type."""
    return self._manifests.get(node_type)

  def get_handler_cls(self, node_type: str) -> Optional[Any]:
    """Retrieves the handler class for a given node type."""
    return self._handlers.get(node_type)

  def list_manifests(self) -> List[PluginManifest]:
    """Returns all registered plugin manifests."""
    return list(self._manifests.values())

  def is_registered(self, node_type: str) -> bool:
    """Checks if a node type is registered."""
    return node_type in self._manifests

  def load_manifest_file(self, file_path: Path) -> PluginManifest:
    """Loads a PluginManifest from a JSON file and registers it."""
    with open(file_path, "r", encoding="utf-8") as f:
      data = json.load(f)
    manifest = PluginManifest.model_validate(data)
    self.register_plugin(manifest)
    return manifest

  def load_directory(self, dir_path: Path) -> List[PluginManifest]:
    """Scans a directory for plugin.json files and registers them."""
    loaded = []
    if not dir_path.exists() or not dir_path.is_dir():
      return loaded

    for json_file in dir_path.glob("**/plugin.json"):
      try:
        manifest = self.load_manifest_file(json_file)
        loaded.append(manifest)
      except Exception as exc:
        logger.warning(f"Failed to load plugin manifest from {json_file}: {exc}")
    return loaded


# Default global plugin registry
default_plugin_registry = PluginRegistry()


def _initialize_builtin_script_plugins():
  """Registers default Stage 4 script node plugins (Python & JavaScript)."""
  # 1. Python Script Plugin
  python_manifest = PluginManifest(
      id="flowforge.python-script",
      name="Python Script",
      version="1.0.0",
      node_type="python_script",
      category="scripting",
      description="Controlled Python execution in an isolated subprocess with AST safety filtering.",
      runner=PluginRunnerType.PYTHON,
      inputs=[
          PortDefinition(
              name="input",
              port_type=PortType.ANY,
              description="Payload passed as input dictionary to main(inputs)",
              required=False,
          )
      ],
      outputs=[
          PortDefinition(
              name="output",
              port_type=PortType.ANY,
              description="Dictionary returned by main(inputs)",
              required=True,
          )
      ],
      default_config={
          "code": "def main(inputs):\n    # Custom Python logic\n    val = inputs.get('input', {})\n    return {'result': val}\n",
          "entrypoint": "main",
          "timeout_seconds": 5.0,
      },
  )
  default_plugin_registry.register_plugin(python_manifest)

  # 2. JavaScript Script Plugin
  js_manifest = PluginManifest(
      id="flowforge.javascript-script",
      name="JavaScript Script",
      version="1.0.0",
      node_type="javascript_script",
      category="scripting",
      description="Controlled JavaScript execution in an isolated Node.js VM context.",
      runner=PluginRunnerType.JAVASCRIPT,
      inputs=[
          PortDefinition(
              name="input",
              port_type=PortType.ANY,
              description="Payload passed as input object to main(inputs)",
              required=False,
          )
      ],
      outputs=[
          PortDefinition(
              name="output",
              port_type=PortType.ANY,
              description="Object returned by main(inputs)",
              required=True,
          )
      ],
      default_config={
          "code": "function main(inputs) {\n    // Custom JavaScript logic\n    const val = inputs.input || {};\n    return { result: val };\n}\n",
          "entrypoint": "main",
          "timeout_seconds": 5.0,
      },
  )
  default_plugin_registry.register_plugin(js_manifest)


_initialize_builtin_script_plugins()
