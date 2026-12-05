import { Link } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import { Money, DateText } from '../../components/ui/format';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Payment } from '../../types';

export default function PaymentsListPage() {
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<Payment>('payments', '/payments/');

  return (
    <div>
      <PageHeader title="পেমেন্ট" />
      <DataTable
        columns={[
          {
            key: 'paid_at',
            label: 'সময়',
            cell: (r) => (
              <Link to={`/payments/${r.id}`} className="text-primary hover:underline">
                <DateText value={r.paid_at} />
              </Link>
            ),
          },
          { key: 'method', label: 'মাধ্যম' },
          { key: 'amount', label: 'পরিমাণ', align: 'right', cell: (r) => <Money value={r.amount} /> },
          { key: 'status', label: 'অবস্থা', cell: (r) => <StatusBadge status={r.status} /> },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো পেমেন্ট নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
