import { Background, Controls, MiniMap, ReactFlow } from '@xyflow/react'
import {
  type Edge,
  type Node,
  Position,
  ReactFlowProvider,
} from '@xyflow/react'
import { Network } from 'lucide-react'
import { useMemo } from 'react'

import { BlockShell } from './BlockShell'
import type { HierarchyBlockT, HierarchyNode } from '@/api/types'

/**
 * HierarchyBlock — a real node graph using @xyflow/react (react-flow v12).
 * The old card rendered a nested <ul> while reactflow sat unused. This lays
 * the tree out top-down with the root at the top and children below.
 */
export function HierarchyBlock({ block }: { block: HierarchyBlockT }) {
  const { nodes, edges } = useHierarchyLayout(block.payload.root)

  return (
    <BlockShell
      title={block.title}
      icon={Network}
      eyebrow="hierarchy"
      narration={block.narration}
      citations={block.citations}
      bodyClassName="h-[320px] p-0"
    >
      <ReactFlowProvider>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          proOptions={{ hideAttribution: true }}
          nodesDraggable={false}
          nodesConnectable={false}
          elementsSelectable={false}
          zoomOnScroll={false}
          panOnScroll
        >
          <Background gap={16} size={1} color="rgba(255,255,255,0.04)" />
          <MiniMap
            pannable
            zoomable
            nodeColor={() => 'var(--color-surface-3)'}
            maskColor="rgba(0,0,0,0.4)"
            style={{ background: 'var(--color-surface)' }}
          />
          <Controls
            showInteractive={false}
            className="!border-hair !bg-surface-2"
          />
        </ReactFlow>
      </ReactFlowProvider>
    </BlockShell>
  )
}

/**
 * Walk the tree, assign ids, and produce a simple layered layout:
 * root at top center; each depth level laid out across a row. The backend
 * caps depth at 5, so this stays bounded.
 */
function useHierarchyLayout(root: HierarchyNode) {
  return useMemo(() => {
    const nodes: Node[] = []
    const edges: Edge[] = []
    const NODE_W = 150
    const NODE_H = 44
    const X_GAP = 24
    const Y_GAP = 80

    // First pass: count leaves under each node (for horizontal spacing).
    const leafCount = (n: HierarchyNode): number => {
      const kids = n.children ?? []
      if (kids.length === 0) return 1
      return kids.reduce((s, k) => s + leafCount(k), 0)
    }

    // Recursive placement. Returns { id, centerX }.
    let idCounter = 0
    const place = (
      n: HierarchyNode,
      depth: number,
      leftEdge: number,
    ): { id: string; centerX: number } => {
      const id = `n${idCounter++}`
      const kids = n.children ?? []
      const myLeaves = leafCount(n)
      const subtreeWidth = myLeaves * NODE_W + Math.max(0, myLeaves - 1) * X_GAP
      const centerX = leftEdge + subtreeWidth / 2

      nodes.push({
        id,
        position: { x: centerX - NODE_W / 2, y: depth * (NODE_H + Y_GAP) },
        data: { label: n.label },
        style: {
          width: NODE_W,
          height: NODE_H,
          background: depth === 0 ? 'var(--color-accent-soft)' : 'var(--color-surface-2)',
          color: depth === 0 ? 'var(--color-accent)' : 'var(--color-ink)',
          border:
            depth === 0
              ? '1px solid var(--color-accent)'
              : '1px solid var(--color-hair)',
          borderRadius: 10,
          fontSize: 12,
          fontWeight: depth === 0 ? 600 : 500,
        },
        sourcePosition: Position.Bottom,
        targetPosition: Position.Top,
      })

      let cursor = leftEdge
      for (const kid of kids) {
        const result = place(kid, depth + 1, cursor)
        cursor += leafCount(kid) * NODE_W + Math.max(0, leafCount(kid) - 1) * X_GAP + X_GAP
        edges.push({
          id: `e${id}-${result.id}`,
          source: id,
          target: result.id,
          type: 'smoothstep',
          style: { stroke: 'var(--color-hair-strong)', strokeWidth: 1.5 },
        })
      }
      return { id, centerX }
    }

    place(root, 0, 0)
    return { nodes, edges }
  }, [root])
}
