interface LoadingStateProps {
  count: number;
}

export function LoadingState({ count }: LoadingStateProps) {
  return (
    <div className="loading-state" role="status" aria-live="polite">
      <span className="loading-spinner" aria-hidden="true" />
      <div>
        <strong>Analizando {count} comentarios</strong>
        <p>Amazon Comprehend esta procesando tus datos.</p>
      </div>
    </div>
  );
}
