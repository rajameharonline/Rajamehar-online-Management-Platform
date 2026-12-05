import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import Button from '../../components/ui/Button';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import FilterBar from '../../components/table/FilterBar';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import StatusBadge from '../../components/ui/StatusBadge';
import Tabs from '../../components/ui/Tabs';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Connection } from '../../types';

const NO_FILTER = {};

export default function ConnectionsListPage() {
  const navigate = useNavigate();
  const [live, setLive] = useState('all');
  const { rows, count, isLoading, error, page, setPage, search, setSearch } = usePaginatedQuery<Connection>(
    'connections',
    '/connections/',
    live === 'all' ? NO_FILTER : { online: live },
  );

  return (
    <div>
      <PageHeader
        title="সংযোগ"
        actions={
          <PermissionGate roles={['admin', 'billing', 'support', 'noc']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => navigate('/connections/new')}>
              নতুন সংযোগ
            </Button>
          </PermissionGate>
        }
      />
      <Tabs
        items={[
          { value: 'all', label: 'সব' },
          { value: 'online', label: 'অনলাইন' },
          { value: 'offline', label: 'অফলাইন' },
          { value: 'unknown', label: 'অজানা' },
        ]}
        value={live}
        onChange={(v) => {
          setLive(v);
          setPage(1);
        }}
      />
      <FilterBar search={search} onSearchChange={setSearch} />
      <DataTable
        columns={[
          {
            key: 'pppoe_username',
            label: 'ইউজারনেম',
            priority: 1,
            cell: (r) => <Link to={`/connections/${r.id}`} className="text-primary hover:underline">{r.pppoe_username ?? '—'}</Link>,
          },
          { key: 'status', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.status} /> },
          { key: 'online_status', label: 'লাইভ', priority: 1, cell: (r) => <StatusBadge status={r.online_status ?? 'unknown'} /> },
          { key: 'type', label: 'ধরন', priority: 2 },
          { key: 'sync_status', label: 'সিঙ্ক', priority: 3, cell: (r) => <StatusBadge status={r.sync_status} /> },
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
