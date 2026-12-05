import Papa from "papaparse";

import type { CommentInput } from "@/types/analysis";
import { validateComments } from "./validation";

export function parseCommentsCsv(csvText: string): CommentInput[] {
  const parsed = Papa.parse<Record<string, string>>(csvText, {
    header: true,
    skipEmptyLines: "greedy",
    transformHeader: (header) => header.trim().toLowerCase(),
  });

  if (parsed.errors.length > 0) {
    const firstError = parsed.errors[0];
    throw new Error(
      `No se pudo leer el CSV${firstError.row === undefined ? "" : ` en la fila ${firstError.row + 2}`}: ${firstError.message}`
    );
  }

  const headers = parsed.meta.fields ?? [];
  if (!headers.includes("comment")) {
    throw new Error('El CSV debe incluir una columna llamada "comment".');
  }

  const comments = parsed.data.map((row, index): CommentInput => {
    const text = row.comment?.trim() ?? "";
    if (!text) {
      throw new Error(`El comentario de la fila ${index + 2} esta vacio.`);
    }

    const id = row.id?.trim();
    return id ? { id, text } : { text };
  });

  validateComments(comments);
  return comments;
}
