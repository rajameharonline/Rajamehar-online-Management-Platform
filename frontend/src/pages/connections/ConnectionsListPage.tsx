import { Link } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import FilterBar from '../../components/table/FilterBar';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Connection } from '../../types';

export default function ConnectionsListPage() {
  const { rows, count, isLoading, error, page, setPage, search, setSearch } =
    usePaginatedQuery<Connection>('connections', '/connections/');

  return (
    <div>
      <PageHeader title="সংযোগ" />
      <FilterBar search={search} onSearchChange={setSearch} />
      <DataTable
        columns={[
          {
            key: 'pppoe_username',
            label: 'ইউজারনেম',
            cell: (r) => <Link to={`/connections/${r.id}`} className="text-primary hover:underline">{r.pppoe_username ?? '—'}</Link>,
          },
          { key: 'type', label: 'ধরন' },
          { key: 'sync_status', label: 'সিঙ্ক', cell: (r) => <StatusBadge status={r.sync_status} /> },
          { key: 'status', label: 'অবস্থা', cell: (r) => <StatusBadge status={r.status} /> },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো সংযোগ নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
