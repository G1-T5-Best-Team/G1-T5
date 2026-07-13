/**
 * HierarchyCard.tsx — org-style diagram via nested list.
 *
 * Purpose: one of the six visualization cards driven by the block envelope.
 *
 * Owner: OMARSALMAN1510
 */

import type {
  Block,
  HierarchyPayload,
  HierarchyNode,
} from "../../api/types";

interface HierarchyCardProps {
  block: Block;
}

function TreeNode({ node }: { node: HierarchyNode }) {
  return (
    <li style={{ marginBottom: 8 }}>
      <strong>{node.label}</strong>

      {node.children && node.children.length > 0 && (
        <ul
          style={{
            marginTop: 8,
            paddingLeft: 20,
          }}
        >
          {node.children.map((child, index) => (
            <TreeNode key={`${child.label}-${index}`} node={child} />
          ))}
        </ul>
      )}
    </li>
  );
}

export function HierarchyCard({ block }: HierarchyCardProps) {
  const payload = block.payload as HierarchyPayload;

  return (
    <div
      style={{
        background: "#fff",
        borderRadius: 14,
        padding: 24,
        border: "1px solid #e5e7eb",
        boxShadow: "0 2px 10px rgba(0,0,0,.05)",
      }}
    >
      <h2>{block.title}</h2>

      <ul
        style={{
          marginTop: 20,
          paddingLeft: 20,
        }}
      >
        <TreeNode node={payload.root} />
      </ul>

      <hr />

      <p>{block.narration}</p>

      {block.citations.length > 0 && (
        <div
          style={{
            display: "flex",
            gap: 8,
            flexWrap: "wrap",
            marginTop: 16,
          }}
        >
          {block.citations.map((citation) => (
            <span
              key={`${citation.meeting_id}-${citation.chunk_id}`}
              style={{
                background: "#dbeafe",
                color: "#1d4ed8",
                padding: "4px 10px",
                borderRadius: 999,
                fontSize: 12,
              }}
            >
              Meeting {citation.meeting_id} • Chunk {citation.chunk_id}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

export default HierarchyCard;