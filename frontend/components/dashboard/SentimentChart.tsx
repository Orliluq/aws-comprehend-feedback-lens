import type { AnalysisSummary } from "@/types/analysis";

interface SentimentChartProps {
  summary: AnalysisSummary;
}

const segments = [
  { key: "positive", label: "Positivo", color: "#17a77b" },
  { key: "negative", label: "Negativo", color: "#e56b6f" },
  { key: "neutral", label: "Neutral", color: "#8291a7" },
  { key: "mixed", label: "Mixto", color: "#e5a944" },
] as const;

export function SentimentChart({ summary }: SentimentChartProps) {
  let cursor = 0;
  const gradient = segments
    .map((segment) => {
      const start = cursor;
      cursor += summary.total
        ? (summary[segment.key] / summary.total) * 100
        : 0;
      return `${segment.color} ${start}% ${cursor}%`;
    })
    .join(", ");

  return (
    <section className="panel sentiment-panel">
      <div className="panel__heading">
        <div>
          <span className="eyebrow">Distribucion</span>
          <h2>Panorama de sentimiento</h2>
        </div>
        <span className="panel__caption">{summary.total} comentarios</span>
      </div>
      <div className="sentiment-chart">
        <div
          className={`sentiment-donut${summary.total ? "" : " sentiment-donut--empty"}`}
          role="img"
          aria-label={`Distribucion: ${summary.positive} positivos, ${summary.negative} negativos, ${summary.neutral} neutrales y ${summary.mixed} mixtos`}
          style={{ background: summary.total ? `conic-gradient(${gradient})` : undefined }}
        >
          <div className="sentiment-donut__center">
            <strong>{summary.total}</strong>
            <span>comentarios</span>
          </div>
        </div>
        <ul className="sentiment-legend">
          {segments.map((segment) => (
            <li key={segment.key}>
              <span
                className="sentiment-legend__swatch"
                style={{ backgroundColor: segment.color }}
              />
              <span>{segment.label}</span>
              <strong>{summary[segment.key]}</strong>
            </li>
          ))}
        </ul>
      </div>
    </section>
  );
}
