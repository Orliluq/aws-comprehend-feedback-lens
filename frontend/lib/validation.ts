import type { CommentInput } from "@/types/analysis";

export const MAX_FILE_BYTES = 2 * 1024 * 1024;
export const MAX_COMMENTS = 250;
export const MAX_TEXT_BYTES = 5000;

export function validateCsvFile(file: File): string | null {
  if (!file.name.toLowerCase().endsWith(".csv")) {
    return "Selecciona un archivo con extension .csv.";
  }
  if (file.size === 0) {
    return "El archivo esta vacio.";
  }
  if (file.size > MAX_FILE_BYTES) {
    return "El archivo no puede superar los 2 MB.";
  }
  return null;
}

export function validateComments(comments: CommentInput[]): void {
  if (comments.length === 0) {
    throw new Error("El CSV no contiene comentarios para analizar.");
  }
  if (comments.length > MAX_COMMENTS) {
    throw new Error(`El maximo permitido es de ${MAX_COMMENTS} comentarios.`);
  }

  comments.forEach((comment, index) => {
    if (!comment.text.trim()) {
      throw new Error(`El comentario de la fila ${index + 2} esta vacio.`);
    }
    if (new TextEncoder().encode(comment.text).length > MAX_TEXT_BYTES) {
      throw new Error(
        `El comentario de la fila ${index + 2} supera los ${MAX_TEXT_BYTES} bytes.`
      );
    }
  });
}
