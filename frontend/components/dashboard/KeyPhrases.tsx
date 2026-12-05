import type { AnalysisResult } from "@/types/analysis";

interface KeyPhrasesProps {
  results: AnalysisResult[];
}

export function KeyPhrases({ results }: KeyPhrasesProps) {
  const counts = new Map<string, number>();
  for (const result of results) {
    for (const phrase of result.keyPhrases) {
      const normalized = phrase.trim();
      if (normalized) {
        counts.set(normalized, (counts.get(normalized) ?? 0) + 1);
      }
    }
  }
  const phrases = [...counts.entries()]
    .sort((left, right) => right[1] - left[1] || left[0].localeCompare(right[0]))
    .slice(0, 12);

  return (
    <section className="panel phrases-panel">
      <div className="panel__heading">
        <div>
          <span className="eyebrow">Temas recurrentes</span>
          <h2>Frases clave</h2>
        </div>
        <span className="panel__caption">{counts.size} unicas</span>
      </div>
      {phrases.length === 0 ? (
        <p className="empty-note">No se detectaron frases clave.</p>
      ) : (
        <ul className="phrase-list">
          {phrases.map(([phrase, count]) => (
            <li className="phrase-chip" key={phrase}>
              <span>{phrase}</span>
              <strong>{count}</strong>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
