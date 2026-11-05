"""Directed Acyclic Graph (DAG) Validator & Topological Scheduler."""

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from engine.nodes.registry import NodeRegistry, default_registry
from engine.schemas.workflow import WorkflowGraph, WorkflowNode, WorkflowEdge, PortType


@dataclass
class DAGValidationError:
  """Structured, actionable validation error."""

  code: str
  message: str
  node_id: Optional[str] = None
  edge_id: Optional[str] = None
  details: Dict[str, str] = field(default_factory=dict)


@dataclass
class DAGValidationResult:
  """Complete result of DAG validation and scheduling."""

  is_valid: bool
  errors: List[DAGValidationError] = field(default_factory=list)
  topological_order: List[str] = field(default_factory=list)
  execution_levels: List[List[str]] = field(default_factory=list)
  dependencies: Dict[str, Set[str]] = field(default_factory=dict)
  dependents: Dict[str, Set[str]] = field(default_factory=dict)


class DAGValidator:
  """Validates workflow graphs, verifies typed port connections,

  detects cycles via Kahn's algorithm, and generates deterministic topological
  execution orders.
  """

  def __init__(self, registry: Optional[NodeRegistry] = None):
    self.registry = registry or default_registry

  def validate(self, graph: WorkflowGraph) -> DAGValidationResult:
    errors: List[DAGValidationError] = []

    # 1. Validate empty graph
    if not graph.nodes:
      errors.append(
          DAGValidationError(
              code="EMPTY_GRAPH",
              message="Workflow graph must contain at least one node.",
          )
      )
      return DAGValidationResult(is_valid=False, errors=errors)

    # 2. Check for duplicate node IDs and validate node definitions
    node_map: Dict[str, WorkflowNode] = {}
    seen_node_ids: Set[str] = set()

    for node in graph.nodes:
      if not node.id or not node.id.strip():
        errors.append(
            DAGValidationError(
                code="INVALID_NODE_ID",
                message="Node ID cannot be empty or whitespace.",
            )
        )
        continue

      if node.id in seen_node_ids:
        errors.append(
            DAGValidationError(
                code="DUPLICATE_NODE_ID",
                message=f"Duplicate node ID detected: '{node.id}'",
                node_id=node.id,
            )
        )
      else:
        seen_node_ids.add(node.id)
        node_map[node.id] = node

      # Verify registered node type
      node_def = self.registry.get(node.type)
      if not node_def:
        errors.append(
            DAGValidationError(
                code="UNKNOWN_NODE_TYPE",
                message=(
                    f"Node '{node.id}' references unknown node type"
                    f" '{node.type}'."
                ),
                node_id=node.id,
                details={"supported_types": str(self.registry.list_node_types())},
            )
        )
      else:
        # Validate node configuration
        config_errors = node_def.validate_config(node.config)
        for cfg_err in config_errors:
          errors.append(
              DAGValidationError(
                  code="INVALID_NODE_CONFIG",
                  message=f"Node '{node.id}' configuration error: {cfg_err}",
                  node_id=node.id,
              )
          )

    # 3. Check for at least one start node
    start_nodes = [n for n in graph.nodes if n.type == "start"]
    if not start_nodes:
      errors.append(
          DAGValidationError(
              code="MISSING_START_NODE",
              message="Workflow graph must contain at least one 'start' node.",
          )
      )

    # 4. Check for edge validity and port compatibility
    seen_edge_ids: Set[str] = set()
    dependencies: Dict[str, Set[str]] = {nid: set() for nid in node_map}
    dependents: Dict[str, Set[str]] = {nid: set() for nid in node_map}
    in_degrees: Dict[str, int] = {nid: 0 for nid in node_map}

    for edge in graph.edges:
      if not edge.id or not edge.id.strip():
        errors.append(
            DAGValidationError(
                code="INVALID_EDGE_ID",
                message="Edge ID cannot be empty or whitespace.",
            )
        )
        continue

      if edge.id in seen_edge_ids:
        errors.append(
            DAGValidationError(
                code="DUPLICATE_EDGE_ID",
                message=f"Duplicate edge ID detected: '{edge.id}'",
                edge_id=edge.id,
            )
        )
      seen_edge_ids.add(edge.id)

      # Self-loop check
      if edge.source == edge.target:
        errors.append(
            DAGValidationError(
                code="SELF_LOOP_DETECTED",
                message=(
                    f"Self-loop detected on node '{edge.source}'. A node cannot"
                    " connect to itself."
                ),
                node_id=edge.source,
                edge_id=edge.id,
            )
        )
        continue

      # Validate source and target node existence
      source_node = node_map.get(edge.source)
      target_node = node_map.get(edge.target)

      if not source_node:
        errors.append(
            DAGValidationError(
                code="INVALID_EDGE_SOURCE",
                message=(
                    f"Edge '{edge.id}' references non-existent source node"
                    f" '{edge.source}'."
                ),
                edge_id=edge.id,
                node_id=edge.source,
            )
        )
      if not target_node:
        errors.append(
            DAGValidationError(
                code="INVALID_EDGE_TARGET",
                message=(
                    f"Edge '{edge.id}' references non-existent target node"
                    f" '{edge.target}'."
                ),
                edge_id=edge.id,
                node_id=edge.target,
            )
        )

      if source_node and target_node:
        source_def = self.registry.get(source_node.type)
        target_def = self.registry.get(target_node.type)

        # Port existence and type validation
        if source_def and target_def:
          source_handle = edge.source_handle or (
              source_def.output_ports[0].name if source_def.output_ports else ""
          )
          target_handle = edge.target_handle or (
              target_def.input_ports[0].name if target_def.input_ports else ""
          )

          src_port = source_def.get_output_port(source_handle)
          tgt_port = target_def.get_input_port(target_handle)

          if not src_port:
            errors.append(
                DAGValidationError(
                    code="INVALID_OUTPUT_PORT",
                    message=(
                        f"Node '{source_node.id}' has no output port named"
                        f" '{source_handle}'."
                    ),
                    node_id=source_node.id,
                    edge_id=edge.id,
                )
            )
          if not tgt_port:
            errors.append(
                DAGValidationError(
                    code="INVALID_INPUT_PORT",
                    message=(
                        f"Node '{target_node.id}' has no input port named"
                        f" '{target_handle}'."
                    ),
                    node_id=target_node.id,
                    edge_id=edge.id,
                )
            )

          if src_port and tgt_port:
            if not self.registry.is_type_compatible(
                src_port.port_type, tgt_port.port_type
            ):
              errors.append(
                  DAGValidationError(
                      code="PORT_TYPE_MISMATCH",
                      message=(
                          f"Type mismatch on edge '{edge.id}':"
                          f" '{source_node.id}.{src_port.name}'"
                          f" ({src_port.port_type.value}) cannot connect to"
                          f" '{target_node.id}.{tgt_port.name}'"
                          f" ({tgt_port.port_type.value})."
                      ),
                      edge_id=edge.id,
                  )
              )

        # Record dependency
        dependencies[edge.target].add(edge.source)
        dependents[edge.source].add(edge.target)
        in_degrees[edge.target] += 1

    # 5. Check for disconnected non-start nodes (nodes with 0 incoming dependencies that are not start nodes)
    for nid, node in node_map.items():
      if node.type != "start" and in_degrees[nid] == 0:
        errors.append(
            DAGValidationError(
                code="DISCONNECTED_NODE",
                message=(
                    f"Node '{nid}' of type '{node.type}' has no incoming"
                    " dependencies and is not a 'start' node."
                ),
                node_id=nid,
            )
        )

    # If structural errors already found, return early
    if errors:
      return DAGValidationResult(is_valid=False, errors=errors)

    # 6. Cycle Detection and Deterministic Topological Sort via Kahn's Algorithm
    topological_order: List[str] = []
    execution_levels: List[List[str]] = []
    remaining_in_degrees = in_degrees.copy()

    # Initial zero in-degree queue (sorted alphabetically for deterministic tie-breaking)
    current_level = sorted([
        nid for nid, deg in remaining_in_degrees.items() if deg == 0
    ])

    while current_level:
      execution_levels.append(current_level)
      next_level_candidates: Set[str] = set()

      for u in current_level:
        topological_order.append(u)
        for v in dependents[u]:
          remaining_in_degrees[v] -= 1
          if remaining_in_degrees[v] == 0:
            next_level_candidates.add(v)

      current_level = sorted(list(next_level_candidates))

    # If not all nodes were visited, a cycle exists
    if len(topological_order) < len(node_map):
      unvisited_nodes = sorted(
          [nid for nid, deg in remaining_in_degrees.items() if deg > 0]
      )
      errors.append(
          DAGValidationError(
              code="CYCLE_DETECTED",
              message=(
                  "Cycle detected in workflow graph! Cyclic nodes:"
                  f" {unvisited_nodes}"
              ),
              details={"cyclic_nodes": str(unvisited_nodes)},
          )
      )
      return DAGValidationResult(
          is_valid=False,
          errors=errors,
          dependencies=dependencies,
          dependents=dependents,
      )

    return DAGValidationResult(
        is_valid=True,
        errors=[],
        topological_order=topological_order,
        execution_levels=execution_levels,
        dependencies=dependencies,
        dependents=dependents,
    )
