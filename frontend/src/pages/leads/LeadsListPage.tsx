import { Link, useNavigate } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import FilterBar from '../../components/table/FilterBar';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Lead } from '../../types';

export default function LeadsListPage() {
  const navigate = useNavigate();
  const { rows, count, isLoading, error, page, setPage, search, setSearch } =
    usePaginatedQuery<Lead>('leads', '/crm/leads/');

  return (
    <div>
      <PageHeader
        title="লিড"
        actions={
          <PermissionGate roles={['admin', 'billing', 'support', 'noc']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => navigate('/leads/new')}>
              নতুন লিড
            </Button>
          </PermissionGate>
        }
      />
      <FilterBar search={search} onSearchChange={setSearch} />
      <DataTable
        columns={[
          {
            key: 'name',
            label: 'নাম',
            priority: 1,
            cell: (r) => (
              <Link to={`/leads/${r.id}`} className="text-primary hover:underline">
                {r.name}
              </Link>
            ),
          },
          { key: 'status', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.status} /> },
          { key: 'phone', label: 'ফোন', priority: 2 },
          { key: 'source', label: 'উৎস', priority: 3 },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage="কোনো লিড নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
