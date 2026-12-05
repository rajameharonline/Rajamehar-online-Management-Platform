import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { RadiusSession } from '../../types';
import { sessionColumns } from './sessionColumns';

const FILTER = { mac_mismatch: 'true' };

/** PRD §5.2: sessions whose MAC differs from the connection's registered MACs (sharing/clone). */
export default function MacMismatchListPage() {
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<RadiusSession>(
    'mac-mismatches',
    '/monitoring/sessions/',
    FILTER,
  );

  return (
    <div>
      <PageHeader title="MAC মিসম্যাচ" />
      <p className="mb-4 text-sm text-navy/60">
        RADIUS সেশনে দেখা MAC সংযোগে নিবন্ধিত কোনো সক্রিয় MAC-এর সাথে মেলেনি — সম্ভাব্য শেয়ারিং বা ক্লোন।
      </p>
      <DataTable
        columns={sessionColumns(true)}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage="কোনো MAC মিসম্যাচ নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
