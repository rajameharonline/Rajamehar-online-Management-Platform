/** Ticket create/detail pages are not built yet (see CLAUDE.md); this list is read-only for now. */
import { Link } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import FilterBar from '../../components/table/FilterBar';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import { DateText } from '../../components/ui/format';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Ticket } from '../../types';

export default function TicketsListPage() {
  const { rows, count, isLoading, error, page, setPage, search, setSearch } =
    usePaginatedQuery<Ticket>('tickets', '/crm/tickets/');

  return (
    <div>
      <PageHeader title="টিকেট" />
      <FilterBar search={search} onSearchChange={setSearch} />
      <DataTable
        columns={[
          { key: 'ticket_no', label: 'নং', cell: (r) => <Link to={`/tickets/${r.id}`} className="text-primary hover:underline">{r.ticket_no}</Link> },
          { key: 'priority', label: 'অগ্রাধিকার', cell: (r) => <StatusBadge status={r.priority} /> },
          { key: 'sla_due_at', label: 'SLA', cell: (r) => <DateText value={r.sla_due_at} /> },
          { key: 'status', label: 'অবস্থা', cell: (r) => <StatusBadge status={r.status} /> },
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
