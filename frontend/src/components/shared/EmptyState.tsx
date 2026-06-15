import { ClipboardList } from "lucide-react";
/**
 * Empty state placeholder.
 */
interface EmptyStateProps {
  title: string;
  description?: string;
}

export default function EmptyState({ title, description }: EmptyStateProps) {
  return (
    <div className="app-card px-4 py-8 text-center">
      <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-full border-2 border-text-primary bg-pink">
        <ClipboardList className="h-4 w-4 text-text-primary" />
      </div>
      <p className="text-sm font-semibold text-text-primary">{title}</p>
      {description && (
        <p className="mt-1 text-xs text-text-secondary">{description}</p>
      )}
    </div>
  );
}
