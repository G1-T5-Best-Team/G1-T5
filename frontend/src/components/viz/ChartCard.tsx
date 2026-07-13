/**
 * ChartCard.tsx — renders chart payloads (bar/line/pie/scatter) with Recharts.
 *
 * Owner: OMARSALMAN1510
 */

import type { Block, ChartPayload } from "../../api/types";

import {
  ResponsiveContainer,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  ScatterChart,
  Scatter,
} from "recharts";

interface ChartCardProps {
  block: Block;
}

const COLORS = [
  "#2563eb",
  "#16a34a",
  "#dc2626",
  "#f59e0b",
  "#7c3aed",
  "#0891b2",
];

export function ChartCard({ block }: ChartCardProps) {
  const payload = block.payload as ChartPayload;

  const data = payload.series[0]?.points.map((point) => ({
    x: point.x,
    y: point.y,
  })) ?? [];

  const renderChart = () => {
    switch (payload.chart_type) {
      case "bar":
        return (
          <ResponsiveContainer width="100%" height={320}>
            <BarChart data={data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="x" label={{ value: payload.x_label, position: "insideBottom" }} />
              <YAxis label={{ value: payload.y_label, angle: -90, position: "insideLeft" }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="y" fill="#2563eb" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        );

      case "line":
        return (
          <ResponsiveContainer width="100%" height={320}>
            <LineChart data={data}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="x" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line
                type="monotone"
                dataKey="y"
                stroke="#2563eb"
                strokeWidth={3}
              />
            </LineChart>
          </ResponsiveContainer>
        );

      case "pie":
        return (
          <ResponsiveContainer width="100%" height={320}>
            <PieChart>
              <Pie
                data={data}
                dataKey="y"
                nameKey="x"
                outerRadius={110}
                label
              >
                {data.map((_, index) => (
                  <Cell
                    key={index}
                    fill={COLORS[index % COLORS.length]}
                  />
                ))}
              </Pie>

              <Tooltip />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        );

      case "scatter":
        return (
          <ResponsiveContainer width="100%" height={320}>
            <ScatterChart>
              <CartesianGrid />
              <XAxis
                dataKey="x"
                name={payload.x_label}
              />
              <YAxis
                dataKey="y"
                name={payload.y_label}
              />
              <Tooltip cursor={{ strokeDasharray: "3 3" }} />
              <Scatter
                data={data}
                fill="#2563eb"
              />
            </ScatterChart>
          </ResponsiveContainer>
        );

      default:
        return <p>Unsupported chart type.</p>;
    }
  };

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
          marginTop: 20,
          width: "100%",
          height: 320,
        }}
      >
        {renderChart()}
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

export default ChartCard;