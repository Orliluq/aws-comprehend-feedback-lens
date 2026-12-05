export type LanguageCode = "es" | "en" | "pt";
export type Sentiment = "POSITIVE" | "NEGATIVE" | "NEUTRAL" | "MIXED";
export type SentimentFilter = Sentiment | "ALL";

export interface CommentInput {
  id?: string;
  text: string;
}

export interface SentimentScores {
  Positive: number;
  Negative: number;
  Neutral: number;
  Mixed: number;
}

export interface AnalysisResult extends CommentInput {
  sentiment: Sentiment;
  sentimentScore: SentimentScores;
  keyPhrases: string[];
}

export interface AnalysisSummary {
  total: number;
  positive: number;
  negative: number;
  neutral: number;
  mixed: number;
}

export interface AnalysisResponse {
  results: AnalysisResult[];
  summary: AnalysisSummary;
}
