"use client";

import { useMemo, useState } from "react";

import { CommentFilters } from "@/components/dashboard/CommentFilters";
import { CommentsTable } from "@/components/dashboard/CommentsTable";
import { KeyPhrases } from "@/components/dashboard/KeyPhrases";
import { SentimentChart } from "@/components/dashboard/SentimentChart";
import { SummaryCards } from "@/components/dashboard/SummaryCards";
import { CsvUploader } from "@/components/upload/CsvUploader";
import { LoadingState } from "@/components/ui/LoadingState";
import { analyzeComments } from "@/lib/api";
import type {
  AnalysisResponse,
  CommentInput,
  LanguageCode,
  SentimentFilter,
} from "@/types/analysis";

const emptyAnalysis: AnalysisResponse = {
  results: [],
  summary: { total: 0, positive: 0, negative: 0, neutral: 0, mixed: 0 },
};

function downloadFile(filename: string, contents: string, mimeType: string) {
  const blob = new Blob([contents], { type: `${mimeType};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function toCsvCell(value: string | number): string {
  return `"${String(value).replaceAll('"', '""')}"`;
}

export default function HomePage() {
  const [analysis, setAnalysis] = useState<AnalysisResponse | null>(null);
  const [loadingCount, setLoadingCount] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<SentimentFilter>("ALL");
  const [search, setSearch] = useState("");
  const year = new Date().getFullYear();

  async function runAnalysis(
    language: LanguageCode,
    comments: CommentInput[]
  ) {
    setError(null);
    setLoadingCount(comments.length);
    try {
      setAnalysis(await analyzeComments(language, comments));
      setFilter("ALL");
      setSearch("");
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught.message
          : "No se pudo completar el analisis."
      );
    } finally {
      setLoadingCount(0);
    }
  }

  const filteredResults = useMemo(() => {
    if (!analysis) {
      return [];
    }
    const query = search.trim().toLocaleLowerCase();
    return analysis.results.filter((result) => {
      const matchesSentiment = filter === "ALL" || result.sentiment === filter;
      const matchesText =
        !query ||
        result.text.toLocaleLowerCase().includes(query) ||
        result.keyPhrases.some((phrase) =>
          phrase.toLocaleLowerCase().includes(query)
        );
      return matchesSentiment && matchesText;
    });
  }, [analysis, filter, search]);

  function exportJson() {
    if (analysis) {
      downloadFile(
        "feedback-lens-results.json",
        JSON.stringify(analysis, null, 2),
        "application/json"
      );
    }
  }

  function exportCsv() {
    if (!analysis) {
      return;
    }
    const headers = [
      "id",
      "comment",
      "sentiment",
      "positive",
      "negative",
      "neutral",
      "mixed",
      "key_phrases",
    ];
    const rows = analysis.results.map((result) =>
      [
        result.id ?? "",
        result.text,
        result.sentiment,
        result.sentimentScore.Positive,
        result.sentimentScore.Negative,
        result.sentimentScore.Neutral,
        result.sentimentScore.Mixed,
        result.keyPhrases.join("; "),
      ]
        .map(toCsvCell)
        .join(",")
    );
    downloadFile(
      "feedback-lens-results.csv",
      `\uFEFF${headers.join(",")}\r\n${rows.join("\r\n")}`,
      "text/csv"
    );
  }

  const currentAnalysis = analysis ?? emptyAnalysis;

  return (
    <main>
      <header className="topbar">
        <a className="brand" href="/" aria-label="Feedback Lens, inicio">
          <span className="brand__mark" aria-hidden="true">
            <span />
            <span />
            <span />
          </span>
          <span>feedback<span className="brand__light">lens</span></span>
        </a>
        <span className="topbar__tag">
          <span className="topbar__status" />
          Amazon Comprehend
        </span>
      </header>

      <div className="page-shell">
        <section className="hero">
          <div>
            <p className="eyebrow">AI ENGINEERING / NLP</p>
            <h1>Escucha lo que tus clientes quieren decir.</h1>
            <p className="hero__copy">
              Explora el sentimiento y los temas que aparecen en cada comentario.
              Sin almacenar tus datos.
            </p>
          </div>
          <div className="hero__decoration" aria-hidden="true">
            <span className="hero-orbit hero-orbit--one" />
            <span className="hero-orbit hero-orbit--two" />
            <span className="hero-spark">✳</span>
            <span className="hero-node hero-node--one" />
            <span className="hero-node hero-node--two" />
          </div>
        </section>

        <CsvUploader disabled={loadingCount > 0} onAnalyze={runAnalysis} />

        {error && (
          <div className="api-error" role="alert">
            <strong>No se pudo completar el analisis</strong>
            <span>{error}</span>
          </div>
        )}
        {loadingCount > 0 && <LoadingState count={loadingCount} />}

        {analysis && (
          <section className="results-section" aria-label="Resultados del analisis">
            <div className="section-heading">
              <div>
                <span className="eyebrow">Tu informe</span>
                <h2>Resultados del analisis</h2>
              </div>
              <div className="export-actions">
                <button className="button button--secondary" onClick={exportCsv}>
                  Descargar CSV
                </button>
                <button className="button button--secondary" onClick={exportJson}>
                  Descargar JSON
                </button>
              </div>
            </div>

            <SummaryCards summary={analysis.summary} />

            <div className="insights-grid">
              <SentimentChart summary={analysis.summary} />
              <KeyPhrases results={analysis.results} />
            </div>

            <section className="panel comments-panel">
              <div className="panel__heading">
                <div>
                  <span className="eyebrow">Explorador</span>
                  <h2>Comentarios analizados</h2>
                </div>
                <span className="panel__caption">
                  {filteredResults.length} de {analysis.results.length}
                </span>
              </div>
              <CommentFilters
                filter={filter}
                search={search}
                onFilterChange={setFilter}
                onSearchChange={setSearch}
              />
              <CommentsTable results={filteredResults} />
            </section>
          </section>
        )}

        {!analysis && loadingCount === 0 && (
          <div className="empty-dashboard">
            <span className="empty-dashboard__icon" aria-hidden="true">✳</span>
            <p>Tu dashboard aparecera aqui despues del analisis.</p>
          </div>
        )}
      </div>

      <footer className="footer">
        <span>Feedback Lens por Orli Dun</span>
        <span>© {year} Procesamiento con Amazon Comprehend. Todos los derechos reservados.</span>
      </footer>
    </main>
  );
}
