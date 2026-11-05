"""Unit tests for plugin architecture and manifest registry."""

import json
import pytest
from pathlib import Path
from engine.plugins.manifest import PluginManifest, PluginRunnerType
from engine.plugins.registry import PluginRegistry, default_plugin_registry
from engine.schemas.workflow import PortDefinition, PortType


def test_default_plugin_registry_has_builtins():
  """Verifies that default plugin registry comes pre-populated with Python and JS script plugins."""
  assert default_plugin_registry.is_registered("python_script")
  assert default_plugin_registry.is_registered("javascript_script")

  py_manifest = default_plugin_registry.get_manifest("python_script")
  assert py_manifest.name == "Python Script"
  assert py_manifest.runner == PluginRunnerType.PYTHON
  assert len(py_manifest.inputs) >= 1
  assert len(py_manifest.outputs) >= 1
  assert "def main(inputs):" in py_manifest.default_config["code"]

  js_manifest = default_plugin_registry.get_manifest("javascript_script")
  assert js_manifest.name == "JavaScript Script"
  assert js_manifest.runner == PluginRunnerType.JAVASCRIPT
  assert "function main(inputs)" in js_manifest.default_config["code"]


def test_custom_plugin_registration():
  """Verifies registering, querying, and unregistering custom plugins."""
  registry = PluginRegistry()
  manifest = PluginManifest(
      id="com.example.custom-filter",
      name="Custom Filter",
      version="1.2.0",
      node_type="custom_filter",
      category="filtering",
      description="Filters input records according to regex pattern.",
      runner=PluginRunnerType.PYTHON,
      inputs=[PortDefinition(name="records", port_type=PortType.JSON_ARRAY)],
      outputs=[PortDefinition(name="matched", port_type=PortType.JSON_ARRAY)],
      default_config={"pattern": ".*"},
  )

  registry.register_plugin(manifest)
  assert registry.is_registered("custom_filter")
  retrieved = registry.get_manifest("custom_filter")
  assert retrieved.id == "com.example.custom-filter"
  assert len(registry.list_manifests()) == 1

  registry.unregister_plugin("custom_filter")
  assert not registry.is_registered("custom_filter")
  assert len(registry.list_manifests()) == 0


def test_plugin_manifest_file_loading(tmp_path):
  """Verifies loading plugin manifests from disk via plugin.json."""
  plugin_dir = tmp_path / "test_plugin"
  plugin_dir.mkdir()
  manifest_file = plugin_dir / "plugin.json"

  raw_manifest = {
      "id": "org.test.data-enricher",
      "name": "Data Enricher",
      "version=" : "2.0.0",
      "version": "2.0.0",
      "node_type": "data_enricher",
      "category": "enrichment",
      "description": "Enriches stream with local metadata",
      "runner": "javascript",
      "inputs": [{"name": "in", "port_type": "json_object"}],
      "outputs": [{"name": "out", "port_type": "json_object"}],
      "default_config": {"apiKey": "local"},
  }
  manifest_file.write_text(json.dumps(raw_manifest), encoding="utf-8")

  registry = PluginRegistry()
  manifests = registry.load_directory(tmp_path)
  assert len(manifests) == 1
  assert manifests[0].node_type == "data_enricher"
  assert registry.is_registered("data_enricher")
