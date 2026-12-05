import { useState } from 'react';
import { Link } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import { FormField, TextInput } from '../../components/ui/FormField';
import StatCard from '../../components/ui/StatCard';
import { ErrorState, Skeleton } from '../../components/ui/States';
import { Money } from '../../components/ui/format';
import { PAID_VIA_LABEL, todayIso, useDues, usePnl } from './useAccounting';
import type { PaidVia } from '../../types/accounting';

const taka = (v: string) => `৳${Number(v).toLocaleString('bn-BD', { minimumFractionDigits: 2 })}`;
const BUCKETS = [
  ['not_due', 'মেয়াদ বাকি'],
  ['d1_30', '১–৩০ দিন'],
  ['d31_60', '৩১–৬০ দিন'],
  ['d61_90', '৬১–৯০ দিন'],
  ['d90_plus', '৯০+ দিন'],
] as const;

function Row({ label, value, strong }: { label: string; value: string; strong?: boolean }) {
  return (
    <div className={`flex justify-between py-1 text-sm ${strong ? 'border-t border-navy/10 font-semibold' : ''}`}>
      <span>{label}</span>
      <Money value={value} />
    </div>
  );
}

/** PRD §4.2 P1: income, dues and mini P&L. */
export default function FinanceReportPage() {
  const [start, setStart] = useState(todayIso().slice(0, 8) + '01');
  const [end, setEnd] = useState(todayIso());
  const pnl = usePnl(start, end);
  const dues = useDues();
  const p = pnl.data;
  const d = dues.data;

  return (
    <div>
      <PageHeader title="আর্থিক রিপোর্ট" />
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <FormField label="শুরু">
          <TextInput type="date" value={start} max={end} onChange={(e) => setStart(e.target.value)} />
        </FormField>
        <FormField label="শেষ">
          <TextInput type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} />
        </FormField>
      </div>
      {pnl.isLoading && <Skeleton rows={4} />}
      {pnl.error && <ErrorState message="রিপোর্ট আনা যায়নি" />}
      {p && (
        <>
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard label="নিট আয় (ইনভয়েস ভিত্তিক)" value={taka(p.revenue.net)} />
            <StatCard label="খরচ" value={taka(p.expenses.total)} />
            <StatCard label="লাভ / ক্ষতি" value={taka(p.profit)} />
            <StatCard label="নগদ আদায়" value={taka(p.cash.collected)} trend={`নিট নগদ প্রবাহ ${taka(p.cash.net)}`} />
          </div>
          <div className="mb-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
            <div className="rounded-lg border border-navy/10 bg-white p-4 text-navy">
              <h2 className="mb-2 text-sm font-semibold">মিনি P&L</h2>
              <Row label="ইনভয়েস (মোট)" value={p.revenue.invoiced} />
              <Row label="− VAT" value={p.revenue.vat} />
              <Row label="+ লেট ফি" value={p.revenue.late_fees} />
              <Row label="− ছাড় / ক্রেডিট / মাফ" value={p.revenue.credits} />
              <Row label="নিট আয়" value={p.revenue.net} strong />
              {p.expenses.by_category.map((c) => (
                <Row key={c.category} label={`− ${c.category}`} value={c.amount} />
              ))}
              <Row label="লাভ / ক্ষতি" value={p.profit} strong />
            </div>
            <div className="rounded-lg border border-navy/10 bg-white p-4 text-navy">
              <h2 className="mb-2 text-sm font-semibold">আদায় (মাধ্যম অনুযায়ী)</h2>
              {p.cash.by_method.length === 0 && <p className="text-sm text-text-muted">এই সময়ে কোনো আদায় নেই</p>}
              {p.cash.by_method.map((m) => (
                <Row key={m.method} label={`${PAID_VIA_LABEL[m.method as PaidVia] ?? m.method} (${m.count.toLocaleString('bn-BD')})`} value={m.amount} />
              ))}
              <Row label="মোট আদায়" value={p.cash.collected} strong />
            </div>
          </div>
        </>
      )}
      <h2 className="mb-2 text-sm font-semibold text-navy">বকেয়া (আজ পর্যন্ত)</h2>
      {dues.error && <ErrorState message="বকেয়া আনা যায়নি" />}
      {d && (
        <>
          <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
            <StatCard label="মোট বকেয়া" value={taka(d.total)} trend={`${d.customers_count.toLocaleString('bn-BD')} গ্রাহক`} />
            {BUCKETS.map(([k, label]) => (
              <StatCard key={k} label={label} value={taka(d.buckets[k])} />
            ))}
          </div>
          <DataTable
            columns={[
              {
                key: 'customer_name',
                label: 'গ্রাহক',
                priority: 1,
                cell: (c) => (
                  <Link to={`/customers/${c.customer}`} className="text-primary hover:underline">
                    {c.customer_name} ({c.customer_code})
                  </Link>
                ),
              },
              { key: 'due', label: 'বকেয়া', align: 'right', priority: 1, cell: (c) => <Money value={c.due} /> },
              { key: 'invoices', label: 'ইনভয়েস', align: 'right', priority: 2 },
              {
                key: 'oldest_days',
                label: 'মেয়াদোত্তীর্ণ (দিন)',
                align: 'right',
                priority: 2,
                cell: (c) => (c.oldest_days > 0 ? c.oldest_days.toLocaleString('bn-BD') : 'মেয়াদ বাকি'),
              },
            ]}
            rows={d.customers}
            isLoading={false}
            error={null}
            rowKey={(c) => c.customer}
            emptyMessage="কোনো বকেয়া নেই"
          />
        </>
      )}
    </div>
  );
}
