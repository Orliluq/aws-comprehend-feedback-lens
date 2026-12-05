
import { fetchAuthSession } from "aws-amplify/auth";

import type {
  AnalysisResponse,
  AnalysisResult,
  AnalysisSummary,
  CommentInput,
  LanguageCode,
  Sentiment,
  SentimentScores,
} from "@/types/analysis";

const SENTIMENTS: Sentiment[] = ["POSITIVE", "NEGATIVE", "NEUTRAL", "MIXED"];

const SCORE_KEYS: (keyof SentimentScores)[] = [
  "Positive",
  "Negative",
  "Neutral",
  "Mixed",
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isSentimentScores(value: unknown): value is SentimentScores {
  if (!isRecord(value)) {
    return false;
  }

  return SCORE_KEYS.every((key) => {
    const score = value[key];
    return typeof score === "number" && Number.isFinite(score);
  });
}

function isAnalysisResult(value: unknown): value is AnalysisResult {
  if (!isRecord(value) || typeof value.text !== "string") {
    return false;
  }

  if (!SENTIMENTS.includes(value.sentiment as Sentiment)) {
    return false;
  }

  if (value.id !== undefined && typeof value.id !== "string") {
    return false;
  }

  if (
    !isSentimentScores(value.sentimentScore) ||
    !Array.isArray(value.keyPhrases)
  ) {
    return false;
  }

  return value.keyPhrases.every(
    (phrase) => typeof phrase === "string"
  );
}

function isAnalysisSummary(value: unknown): value is AnalysisSummary {
  return (
    isRecord(value) &&
    ["total", "positive", "negative", "neutral", "mixed"].every(
      (key) => Number.isInteger(value[key]) && Number(value[key]) >= 0
    )
  );
}

function parseAnalysisResponse(value: unknown): AnalysisResponse {
  if (
    !isRecord(value) ||
    !Array.isArray(value.results) ||
    !value.results.every(isAnalysisResult) ||
    !isAnalysisSummary(value.summary)
  ) {
    throw new Error(
      "La API devolvió una respuesta con un formato inesperado."
    );
  }

  return {
    results: value.results,
    summary: value.summary,
  };
}

export async function analyzeComments(
  languageCode: LanguageCode,
  comments: CommentInput[]
): Promise<AnalysisResponse> {
  const apiUrl = process.env.NEXT_PUBLIC_API_URL?.trim().replace(/\/+$/, "");

  if (!apiUrl) {
    throw new Error(
      "Falta NEXT_PUBLIC_API_URL. Configura la URL de la API en frontend/.env.local."
    );
  }

  // Retrieve the authenticated user's Cognito access token.
  const session = await fetchAuthSession();
  const accessToken = session.tokens?.accessToken?.toString();

  if (!accessToken) {
    throw new Error(
      "Tu sesión no está activa. Inicia sesión nuevamente."
    );
  }

  const response = await fetch(`${apiUrl}/analyze`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${accessToken}`,
    },
    body: JSON.stringify({ languageCode, comments }),
  });

  let payload: unknown;

  try {
    payload = await response.json();
  } catch {
    throw new Error("La API devolvió una respuesta que no es JSON válido.");
  }

  if (!response.ok) {
    const message =
      isRecord(payload) && typeof payload.error === "string"
        ? payload.error
        : `La solicitud falló (HTTP ${response.status}).`;

    throw new Error(message);
  }

  return parseAnalysisResponse(payload);
}
