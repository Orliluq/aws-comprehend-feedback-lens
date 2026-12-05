"use client";

import { useState } from "react";

import { parseCommentsCsv } from "@/lib/csv";
import { validateCsvFile } from "@/lib/validation";
import type { CommentInput, LanguageCode } from "@/types/analysis";

interface CsvUploaderProps {
  disabled?: boolean;
  onAnalyze: (language: LanguageCode, comments: CommentInput[]) => Promise<void>;
}

const languageNames: Record<LanguageCode, string> = {
  es: "Espanol",
  en: "English",
  pt: "Portugues",
};

export function CsvUploader({ disabled = false, onAnalyze }: CsvUploaderProps) {
  const [file, setFile] = useState<File | null>(null);
  const [language, setLanguage] = useState<LanguageCode>("es");
  const [error, setError] = useState<string | null>(null);
  const [reading, setReading] = useState(false);

  function handleFileChange(event: React.ChangeEvent<HTMLInputElement>) {
    const selected = event.target.files?.[0] ?? null;
    setError(null);
    if (!selected) {
      setFile(null);
      return;
    }

    const fileError = validateCsvFile(selected);
    if (fileError) {
      setFile(null);
      setError(fileError);
      event.target.value = "";
      return;
    }
    setFile(selected);
  }

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || disabled || reading) {
      return;
    }

    setError(null);
    setReading(true);
    try {
      const comments = parseCommentsCsv(await file.text());
      await onAnalyze(language, comments);
    } catch (caught) {
      setError(
        caught instanceof Error ? caught.message : "No se pudo leer el archivo."
      );
    } finally {
      setReading(false);
    }
  }

  return (
    <form className="upload-card" onSubmit={handleSubmit}>
      <div className="upload-card__heading">
        <span className="eyebrow">Analisis de comentarios</span>
        <h2>Convierte feedback en decisiones</h2>
        <p>
          Carga un CSV y analiza sentimientos y frases clave con Amazon
          Comprehend.
        </p>
      </div>

      <label className="field-label" htmlFor="csv-file">
        Archivo CSV
      </label>
      <label className={`file-drop${file ? " file-drop--selected" : ""}`} htmlFor="csv-file">
        <span className="file-drop__icon" aria-hidden="true">
          ↑
        </span>
        <span className="file-drop__title">
          {file ? file.name : "Selecciona un archivo o arrastralo aqui"}
        </span>
        <span className="file-drop__hint">CSV hasta 2 MB · columna comment</span>
        <input
          id="csv-file"
          type="file"
          accept=".csv,text/csv"
          onChange={handleFileChange}
          disabled={disabled || reading}
        />
      </label>

      <div className="upload-card__controls">
        <label className="language-control">
          <span className="field-label">Idioma del comentario</span>
          <select
            value={language}
            onChange={(event) => setLanguage(event.target.value as LanguageCode)}
            disabled={disabled || reading}
          >
            {Object.entries(languageNames).map(([code, name]) => (
              <option key={code} value={code}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <button
          className="button button--primary"
          type="submit"
          disabled={!file || disabled || reading}
        >
          {reading ? "Leyendo CSV..." : "Analizar comentarios"}
          {!reading && <span aria-hidden="true">→</span>}
        </button>
      </div>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}
    </form>
  );
}
