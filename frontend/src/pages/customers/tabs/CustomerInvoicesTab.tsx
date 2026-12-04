import DataTable from '../../../components/table/DataTable';
import { Money } from '../../../components/ui/format';
import StatusBadge from '../../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../../hooks/usePaginatedQuery';
import type { Invoice } from '../../../types';

export default function CustomerInvoicesTab({ customerId }: { customerId: string }) {
  const { rows, isLoading, error } = usePaginatedQuery<Invoice>('customer-invoices', '/billing/invoices/', {
    customer: customerId,
  });
  return (
    <DataTable
      columns={[
        { key: 'invoice_no', label: 'নং' },
        { key: 'period_month', label: 'মাস' },
        { key: 'total', label: 'মোট', align: 'right', cell: (r) => <Money value={r.total} /> },
        { key: 'status', label: 'অবস্থা', cell: (r) => <StatusBadge status={r.status} /> },
      ]}
      rows={rows}
      isLoading={isLoading}
      error={error}
      rowKey={(r) => r.id}
      emptyMessage="কোনো ইনভয়েস নেই"
    />
  );
}
