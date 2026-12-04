/** Every data-showing component must handle these three states (PRD §11.1). */
import type { ReactNode } from 'react';

export function Skeleton({ rows = 4 }: { rows?: number }) {
  return (
    <div className="animate-pulse space-y-2 p-4" role="status" aria-label="লোড হচ্ছে">
      {Array.from({ length: rows }).map((_, i) => (
        <div key={i} className="h-10 rounded bg-surface-muted" />
      ))}
    </div>
  );
}

export function EmptyState({ message, action }: { message: string; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-lg bg-cream/40 p-10 text-center">
      <p className="text-sm text-navy/70">{message}</p>
      {action}
    </div>
  );
}

export function ErrorState({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-lg border border-danger/20 bg-danger/5 p-10 text-center">
      <p className="text-sm text-danger">{message}</p>
      {retry && (
        <button onClick={retry} className="text-sm font-medium text-primary underline">
          আবার চেষ্টা করুন
        </button>
      )}
    </div>
  );
}
