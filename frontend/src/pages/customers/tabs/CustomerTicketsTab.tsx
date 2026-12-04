import { Link } from 'react-router-dom';

import DataTable from '../../../components/table/DataTable';
import StatusBadge from '../../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../../hooks/usePaginatedQuery';
import type { Ticket } from '../../../types';

export default function CustomerTicketsTab({ customerId }: { customerId: string }) {
  const { rows, isLoading, error } = usePaginatedQuery<Ticket>('customer-tickets', '/crm/tickets/', {
    customer: customerId,
  });
  return (
    <DataTable
      columns={[
        { key: 'ticket_no', label: 'নং', cell: (r) => <Link to={`/tickets/${r.id}`} className="text-primary hover:underline">{r.ticket_no}</Link> },
        { key: 'priority', label: 'অগ্রাধিকার', cell: (r) => <StatusBadge status={r.priority} /> },
        { key: 'status', label: 'অবস্থা', cell: (r) => <StatusBadge status={r.status} /> },
      ]}
      rows={rows}
      isLoading={isLoading}
      error={error}
      rowKey={(r) => r.id}
      emptyMessage="কোনো টিকেট নেই"
    />
  );
}
