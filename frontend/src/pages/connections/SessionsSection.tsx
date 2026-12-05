import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { RadiusSession } from '../../types';
import { sessionColumns } from '../monitoring/sessionColumns';

export default function SessionsSection({ connectionId }: { connectionId: string }) {
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<RadiusSession>(
    'connection-sessions',
    '/monitoring/sessions/',
    { connection: connectionId },
  );
  return (
    <div className="mt-6">
      <h2 className="mb-2 text-sm font-semibold text-navy">সেশন (RADIUS)</h2>
      <DataTable
        columns={sessionColumns(false)}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage="কোনো সেশন নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
