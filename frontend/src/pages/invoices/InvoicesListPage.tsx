import { Link } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import FilterBar from '../../components/table/FilterBar';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import { Money, DateText } from '../../components/ui/format';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Invoice } from '../../types';

export default function InvoicesListPage() {
  const { rows, count, isLoading, error, page, setPage, search, setSearch } =
    usePaginatedQuery<Invoice>('invoices', '/billing/invoices/');

  return (
    <div>
      <PageHeader title="ইনভয়েস" />
      <FilterBar search={search} onSearchChange={setSearch} />
      <DataTable
        columns={[
          {
            key: 'invoice_no',
            label: 'নং',
            cell: (r) => (
              <Link to={`/invoices/${r.id}`} className="text-primary hover:underline">
                {r.invoice_no}
              </Link>
            ),
          },
          { key: 'period_month', label: 'মাস', cell: (r) => <DateText value={r.period_month} /> },
          { key: 'total', label: 'মোট', align: 'right', cell: (r) => <Money value={r.total} /> },
          { key: 'due_date', label: 'মেয়াদ', cell: (r) => <DateText value={r.due_date} /> },
          { key: 'status', label: 'অবস্থা', cell: (r) => <StatusBadge status={r.status} /> },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো ইনভয়েস নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
