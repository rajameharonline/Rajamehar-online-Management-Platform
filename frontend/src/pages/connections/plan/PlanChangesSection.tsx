import { Link } from 'react-router-dom';

import DataTable from '../../../components/table/DataTable';
import { DateTimeText, Money } from '../../../components/ui/format';
import { usePlanChanges } from './usePlanChange';

/** Plan change history with what each change billed. Hidden when there were none. */
export default function PlanChangesSection({ connectionId }: { connectionId: string }) {
  const { data, isLoading, error } = usePlanChanges(connectionId);
  if (!isLoading && !error && (data ?? []).length === 0) return null;
  return (
    <section className="mt-6">
      <h2 className="mb-2 text-sm font-semibold text-navy">প্ল্যান পরিবর্তনের ইতিহাস</h2>
      <DataTable
        columns={[
          { key: 'changed_at', label: 'সময়', priority: 1, cell: (r) => <DateTimeText value={r.changed_at} /> },
          { key: 'to_plan', label: 'পরিবর্তন', priority: 1, cell: (r) => `${r.from_plan} → ${r.to_plan}` },
          {
            key: 'prorata_amount',
            label: 'প্রো-রেটা',
            align: 'right',
            priority: 2,
            cell: (r) =>
              r.invoice ? (
                <Link to={`/invoices/${r.invoice}`} className="text-primary hover:underline">
                  <Money value={r.prorata_amount} />
                </Link>
              ) : (
                <span>
                  <Money value={r.prorata_amount} />
                  {r.adjustment_pending && <span className="ml-1 text-xs text-navy/50">(অনুমোদন বাকি)</span>}
                </span>
              ),
          },
          { key: 'reason', label: 'কারণ', priority: 3 },
          { key: 'changed_by', label: 'করেছেন', priority: 3, cell: (r) => r.changed_by ?? '—' },
        ]}
        rows={data ?? []}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage="কোনো পরিবর্তন নেই"
      />
    </section>
  );
}
