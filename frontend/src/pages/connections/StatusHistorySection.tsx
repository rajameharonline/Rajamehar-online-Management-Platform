import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import { DateTimeText } from '../../components/ui/format';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { StatusLogEntry } from '../../types';
import { formatMinutes } from '../reports/useDowntimeReport';

type Row = StatusLogEntry & { minutes: number | null };

/** Live-status transitions, newest first; each lasted until the next (newer) one, or until now. */
export default function StatusHistorySection({ connectionId }: { connectionId: string }) {
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<StatusLogEntry>(
    'connection-status-history',
    '/monitoring/status-history/',
    { connection: connectionId },
  );
  const withDuration: Row[] = rows.map((r, i) => {
    const until = i > 0 ? Date.parse(rows[i - 1].changed_at) : page === 1 ? Date.now() : null;
    return { ...r, minutes: until === null ? null : (until - Date.parse(r.changed_at)) / 60000 };
  });
  return (
    <div className="mt-6">
      <h2 className="mb-2 text-sm font-semibold text-navy">লাইভ স্ট্যাটাস ইতিহাস</h2>
      <DataTable
        columns={[
          { key: 'status', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.status} /> },
          { key: 'changed_at', label: 'থেকে', priority: 1, cell: (r) => <DateTimeText value={r.changed_at} /> },
          {
            key: 'minutes',
            label: 'স্থায়িত্ব',
            align: 'right',
            priority: 2,
            cell: (r) => (r.minutes === null ? '—' : formatMinutes(r.minutes)),
          },
        ]}
        rows={withDuration}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage="এখনো কোনো ইতিহাস নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
