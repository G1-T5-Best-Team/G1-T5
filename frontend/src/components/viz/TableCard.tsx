/**
 * TableCard.tsx — renders table payloads; horizontal scroll on overflow.
 *
 * Purpose: one of the six visualization cards driven by the block envelope.
 *
 * Owner: OMARSALMAN1510
 */

import type { Block, TablePayload } from "../../api/types";

interface TableCardProps {
  block: Block;
}

export function TableCard({ block }: TableCardProps) {
  const payload = block.payload as TablePayload;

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

      <div
        style={{
          overflowX: "auto",
          marginTop: 20,
        }}
      >
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
          }}
        >
          <thead>
            <tr>
              {payload.columns.map((column) => (
                <th
                  key={column}
                  style={{
                    textAlign: "left",
                    padding: "12px",
                    background: "#f3f4f6",
                    borderBottom: "2px solid #e5e7eb",
                  }}
                >
                  {column}
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {payload.rows.map((row, index) => (
              <tr key={index}>
                {row.map((cell, i) => (
                  <td
                    key={i}
                    style={{
                      padding: "12px",
                      borderBottom: "1px solid #e5e7eb",
                    }}
                  >
                    {cell}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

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

export default TableCard;