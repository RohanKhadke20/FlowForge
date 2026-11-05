/**
 * FlowForge Graph History Manager (Undo / Redo Stack).
 * Pure immutable state snapshots with bounded size (max 50 states).
 */

import { Node, Edge } from '@xyflow/react';
import { FlowForgeNodeData } from '../types/workflow';

export interface GraphSnapshot {
  nodes: Node<FlowForgeNodeData>[];
  edges: Edge[];
}

export class HistoryManager {
  private past: GraphSnapshot[] = [];
  private future: GraphSnapshot[] = [];
  private maxDepth: number;

  constructor(maxDepth = 50) {
    this.maxDepth = maxDepth;
  }

  canUndo(): boolean {
    return this.past.length > 0;
  }

  canRedo(): boolean {
    return this.future.length > 0;
  }

  push(current: GraphSnapshot): void {
    // Clone snapshot deeply to ensure immutability
    const snapshot: GraphSnapshot = {
      nodes: JSON.parse(JSON.stringify(current.nodes)),
      edges: JSON.parse(JSON.stringify(current.edges)),
    };

    this.past.push(snapshot);
    if (this.past.length > this.maxDepth) {
      this.past.shift();
    }
    // Any new edit invalidates the redo branch
    this.future = [];
  }

  undo(current: GraphSnapshot): GraphSnapshot | null {
    if (!this.canUndo()) return null;

    const previous = this.past.pop()!;
    // Push current onto future
    this.future.push({
      nodes: JSON.parse(JSON.stringify(current.nodes)),
      edges: JSON.parse(JSON.stringify(current.edges)),
    });

    return {
      nodes: JSON.parse(JSON.stringify(previous.nodes)),
      edges: JSON.parse(JSON.stringify(previous.edges)),
    };
  }

  redo(current: GraphSnapshot): GraphSnapshot | null {
    if (!this.canRedo()) return null;

    const next = this.future.pop()!;
    // Push current onto past
    this.past.push({
      nodes: JSON.parse(JSON.stringify(current.nodes)),
      edges: JSON.parse(JSON.stringify(current.edges)),
    });

    return {
      nodes: JSON.parse(JSON.stringify(next.nodes)),
      edges: JSON.parse(JSON.stringify(next.edges)),
    };
  }

  clear(): void {
    this.past = [];
    this.future = [];
  }
}
