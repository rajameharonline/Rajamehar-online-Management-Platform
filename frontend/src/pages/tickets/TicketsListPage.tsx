import { Link, useNavigate } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import FilterBar from '../../components/table/FilterBar';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import Icon from '../../components/ui/Icon';
import { DateText } from '../../components/ui/format';
import PermissionGate from '../../components/ui/PermissionGate';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Ticket } from '../../types';

export default function TicketsListPage() {
  const navigate = useNavigate();
  const { rows, count, isLoading, error, page, setPage, search, setSearch } =
    usePaginatedQuery<Ticket>('tickets', '/crm/tickets/');

  return (
    <div>
      <PageHeader
        title="টিকেট"
        actions={
          <PermissionGate roles={['admin', 'billing', 'support', 'noc']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => navigate('/tickets/new')}>
              নতুন টিকেট
            </Button>
          </PermissionGate>
        }
      />
      <FilterBar search={search} onSearchChange={setSearch} />
      <DataTable
        columns={[
          {
            key: 'ticket_no',
            label: 'নং',
            priority: 1,
            cell: (r) => (
              <Link to={`/tickets/${r.id}`} className="text-primary hover:underline">
                {r.ticket_no}
              </Link>
            ),
          },
          { key: 'status', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.status} /> },
          { key: 'priority', label: 'অগ্রাধিকার', priority: 2, cell: (r) => <StatusBadge status={r.priority} /> },
          { key: 'sla_due_at', label: 'SLA', priority: 3, cell: (r) => <DateText value={r.sla_due_at} /> },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো টিকেট নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
