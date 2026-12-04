/** Row height 40px, sticky header, numbers right-aligned + tabular-nums (PRD §12.6).
 * No page writes <table> directly — only this component and the cells it uses. */
import { EmptyState, ErrorState, Skeleton } from '../ui/States';
import type { Column } from './types';

interface Props<T> {
  columns: Column<T>[];
  rows: T[];
  isLoading: boolean;
  error: Error | null;
  rowKey: (row: T) => string;
  emptyMessage?: string;
}

export default function DataTable<T>({ columns, rows, isLoading, error, rowKey, emptyMessage }: Props<T>) {
  if (isLoading) return <Skeleton />;
  if (error) return <ErrorState message={error.message || 'ডেটা আনতে সমস্যা হয়েছে'} />;
  if (rows.length === 0) return <EmptyState message={emptyMessage ?? 'কোনো তথ্য নেই'} />;

  return (
    <div className="overflow-x-auto rounded-lg border border-navy/10 bg-white">
      <table className="w-full text-sm">
        <thead className="sticky top-0 bg-surface-muted text-xs uppercase text-navy/50">
          <tr>
            {columns.map((c) => (
              <th
                key={c.key}
                className={`h-10 px-3 font-medium ${c.align === 'right' ? 'text-right' : 'text-left'}`}
              >
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={rowKey(row)} className="h-10 border-t border-navy/5 hover:bg-primary-200/10">
              {columns.map((c) => (
                <td key={c.key} className={`px-3 ${c.align === 'right' ? 'text-right' : 'text-left'}`}>
                  {c.cell ? c.cell(row) : String((row as Record<string, unknown>)[c.key] ?? '—')}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
