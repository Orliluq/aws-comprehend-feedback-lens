import type { AnalysisResult } from "@/types/analysis";

interface CommentsTableProps {
  results: AnalysisResult[];
}

const sentimentLabels = {
  POSITIVE: "Positivo",
  NEGATIVE: "Negativo",
  NEUTRAL: "Neutral",
  MIXED: "Mixto",
} as const;

export function CommentsTable({ results }: CommentsTableProps) {
  if (results.length === 0) {
    return <p className="table-empty">No hay comentarios que coincidan con el filtro.</p>;
  }

  return (
    <div className="table-scroll">
      <table className="comments-table">
        <thead>
          <tr>
            <th scope="col">Comentario</th>
            <th scope="col">Sentimiento</th>
            <th scope="col">Confianza</th>
            <th scope="col">Frases clave</th>
          </tr>
        </thead>
        <tbody>
          {results.map((result, index) => {
            const score =
              result.sentimentScore[
                result.sentiment[0] +
                  result.sentiment.slice(1).toLowerCase() as keyof typeof result.sentimentScore
              ];
            return (
              <tr key={result.id ?? `${result.text}-${index}`}>
                <td>
                  {result.id && <span className="comment-id">#{result.id}</span>}
                  <span className="comment-text">{result.text}</span>
                </td>
                <td>
                  <span className={`sentiment-badge sentiment-badge--${result.sentiment.toLowerCase()}`}>
                    <span className="sentiment-dot" />
                    {sentimentLabels[result.sentiment]}
                  </span>
                </td>
                <td className="confidence-cell">{(score * 100).toFixed(1)}%</td>
                <td>
                  <div className="table-phrases">
                    {result.keyPhrases.length
                      ? result.keyPhrases.slice(0, 3).map((phrase) => (
                          <span className="table-phrase" key={phrase}>
                            {phrase}
                          </span>
                        ))
                      : <span className="muted">—</span>}
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
