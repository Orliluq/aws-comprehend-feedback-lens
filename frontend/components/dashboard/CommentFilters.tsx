import type { SentimentFilter } from "@/types/analysis";

interface CommentFiltersProps {
  filter: SentimentFilter;
  search: string;
  onFilterChange: (filter: SentimentFilter) => void;
  onSearchChange: (search: string) => void;
}

const filters: { value: SentimentFilter; label: string }[] = [
  { value: "ALL", label: "Todos" },
  { value: "POSITIVE", label: "Positivos" },
  { value: "NEGATIVE", label: "Negativos" },
  { value: "NEUTRAL", label: "Neutrales" },
  { value: "MIXED", label: "Mixtos" },
];

export function CommentFilters({
  filter,
  search,
  onFilterChange,
  onSearchChange,
}: CommentFiltersProps) {
  return (
    <div className="comment-tools">
      <div className="filter-tabs" aria-label="Filtrar por sentimiento">
        {filters.map((option) => (
          <button
            className={`filter-tab${filter === option.value ? " filter-tab--active" : ""}`}
            key={option.value}
            type="button"
            aria-pressed={filter === option.value}
            onClick={() => onFilterChange(option.value)}
          >
            {option.label}
          </button>
        ))}
      </div>
      <label className="search-field">
        <span className="sr-only">Buscar en comentarios</span>
        <span aria-hidden="true">⌕</span>
        <input
          id="search"
          name="search"
          type="search"
          placeholder="Buscar comentario..."
          value={search}
          onChange={(event) => onSearchChange(event.target.value)}
        />
      </label>
    </div>
  );
}
