/** Row height 40px, sticky header, numbers right-aligned + tabular-nums (PRD §12.6).
 * No page writes <table> directly — only this component and the cells it uses.
 * PRD §12.7: below md, rows render as cards (priority 1/2 fields only); md+ shows the
 * full table, with priority-3 columns hidden until lg. */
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

function cellValue<T>(c: Column<T>, row: T) {
  return c.cell ? c.cell(row) : String((row as Record<string, unknown>)[c.key] ?? '—');
}

export default function DataTable<T>({ columns, rows, isLoading, error, rowKey, emptyMessage }: Props<T>) {
  if (isLoading) return <Skeleton />;
  if (error) return <ErrorState message={error.message || 'ডেটা আনতে সমস্যা হয়েছে'} />;
  if (rows.length === 0) return <EmptyState message={emptyMessage ?? 'কোনো তথ্য নেই'} />;

  const cardColumns = columns.filter((c) => (c.priority ?? 1) <= 2);

  return (
    <>
      <div className="flex flex-col gap-2 md:hidden">
        {rows.map((row) => (
          <div key={rowKey(row)} className="rounded-lg border border-navy/10 bg-white p-3 text-sm">
            {cardColumns.map((c) => (
              <div key={c.key} className="flex items-center justify-between gap-3 py-0.5">
                <span className="text-xs text-navy/50">{c.label}</span>
                <span className={c.align === 'right' ? 'tabular-nums' : ''}>{cellValue(c, row)}</span>
              </div>
            ))}
          </div>
        ))}
      </div>
      <div className="hidden overflow-x-auto rounded-lg border border-navy/10 bg-white md:block">
        <table className="w-full text-sm">
          <thead className="sticky top-0 bg-surface-muted text-xs uppercase text-navy/50">
            <tr>
              {columns.map((c) => (
                <th
                  key={c.key}
                  className={`h-10 px-3 font-medium ${c.align === 'right' ? 'text-right' : 'text-left'} ${
                    c.priority === 3 ? 'hidden lg:table-cell' : ''
                  }`}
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
                  <td
                    key={c.key}
                    className={`px-3 ${c.align === 'right' ? 'text-right' : 'text-left'} ${
                      c.priority === 3 ? 'hidden lg:table-cell' : ''
                    }`}
                  >
                    {cellValue(c, row)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
