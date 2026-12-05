import type { AnalysisSummary } from "@/types/analysis";

interface SummaryCardsProps {
  summary: AnalysisSummary;
}

const cards = [
  { key: "positive", label: "Positivos", color: "positive" },
  { key: "negative", label: "Negativos", color: "negative" },
  { key: "neutral", label: "Neutrales", color: "neutral" },
  { key: "mixed", label: "Mixtos", color: "mixed" },
] as const;

export function SummaryCards({ summary }: SummaryCardsProps) {
  return (
    <section className="summary-grid" aria-label="Resumen de sentimientos">
      <article className="summary-card summary-card--total">
        <span className="summary-card__label">Comentarios analizados</span>
        <strong className="summary-card__value">{summary.total}</strong>
        <span className="summary-card__note">en este archivo</span>
      </article>
      {cards.map((card) => (
        <article className="summary-card" key={card.key}>
          <span className={`sentiment-dot sentiment-dot--${card.color}`} />
          <span className="summary-card__label">{card.label}</span>
          <strong className="summary-card__value">{summary[card.key]}</strong>
          <span className="summary-card__note">
            {summary.total
              ? `${Math.round((summary[card.key] / summary.total) * 100)}% del total`
              : "0% del total"}
          </span>
        </article>
      ))}
    </section>
  );
}
