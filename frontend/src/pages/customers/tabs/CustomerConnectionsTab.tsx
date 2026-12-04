import { Link } from 'react-router-dom';

import DataTable from '../../../components/table/DataTable';
import StatusBadge from '../../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../../hooks/usePaginatedQuery';
import type { Connection } from '../../../types';

export default function CustomerConnectionsTab({ customerId }: { customerId: string }) {
  const { rows, isLoading, error } = usePaginatedQuery<Connection>('customer-connections', '/connections/', {
    customer: customerId,
  });
  return (
    <DataTable
      columns={[
        {
          key: 'pppoe_username',
          label: 'ইউজারনেম',
          cell: (r) => <Link to={`/connections/${r.id}`} className="text-primary hover:underline">{r.pppoe_username ?? '—'}</Link>,
        },
        { key: 'type', label: 'ধরন' },
        { key: 'status', label: 'অবস্থা', cell: (r) => <StatusBadge status={r.status} /> },
      ]}
      rows={rows}
      isLoading={isLoading}
      error={error}
      rowKey={(r) => r.id}
      emptyMessage="কোনো সংযোগ নেই"
    />
  );
}
