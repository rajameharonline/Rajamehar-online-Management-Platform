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
import type { Device } from '../../types';

export default function DevicesListPage() {
  const navigate = useNavigate();
  const { rows, count, isLoading, error, page, setPage, search, setSearch } =
    usePaginatedQuery<Device>('devices', '/network/devices/');

  return (
    <div>
      <PageHeader
        title="নেটওয়ার্ক ডিভাইস"
        actions={
          <PermissionGate roles={['admin', 'noc']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => navigate('/network/devices/new')}>
              নতুন ডিভাইস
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
              <Link to={`/network/devices/${r.id}`} className="text-primary hover:underline">
                {r.name}
              </Link>
            ),
          },
          { key: 'is_active', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.is_active ? 'active' : 'suspended'} /> },
          { key: 'health_status', label: 'হেলথ', priority: 1, cell: (r) => <StatusBadge status={r.health_status} /> },
          { key: 'mgmt_ip', label: 'IP', priority: 2 },
          { key: 'type', label: 'ধরন', priority: 3 },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো ডিভাইস নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
