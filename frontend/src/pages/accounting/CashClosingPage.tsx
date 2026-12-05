import { useState } from 'react';

import { ApiError } from '../../api/client';
import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import Button from '../../components/ui/Button';
import { FormField, TextInput } from '../../components/ui/FormField';
import StatCard from '../../components/ui/StatCard';
import { ErrorState, Skeleton } from '../../components/ui/States';
import { useToast } from '../../components/ui/Toast';
import { DateText, Money } from '../../components/ui/format';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { CashClosing } from '../../types/accounting';
import { todayIso, useCashToday, useCloseCash } from './useAccounting';

const taka = (v: string) => `৳${Number(v).toLocaleString('bn-BD', { minimumFractionDigits: 2 })}`;

/** Daily cash closing (PRD §4.2 P1): expected = my cash collections − my cash expenses. */
export default function CashClosingPage() {
  const [date, setDate] = useState(todayIso());
  const [counted, setCounted] = useState('');
  const [note, setNote] = useState('');
  const [error, setError] = useState('');
  const { data: s, isLoading, error: loadError } = useCashToday(date);
  const close = useCloseCash();
  const toast = useToast();
  const history = usePaginatedQuery<CashClosing>('cash-closings', '/accounting/cash-closings/');
  const diff = counted === '' || !s ? null : Number(counted) - Number(s.expected_cash);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await close.mutateAsync({ business_date: date, counted_cash: counted, note });
      toast('success', 'ক্যাশ ক্লোজ হয়েছে');
      setCounted('');
      setNote('');
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
      toast('danger', 'ক্যাশ ক্লোজ করা যায়নি');
    }
  };

  return (
    <div>
      <PageHeader title="দৈনিক ক্যাশ ক্লোজিং" />
      <FormField label="তারিখ">
        <TextInput type="date" max={todayIso()} value={date} onChange={(e) => setDate(e.target.value)} className="w-48" />
      </FormField>
      {isLoading && <Skeleton rows={3} />}
      {loadError && <ErrorState message="তথ্য আনা যায়নি" />}
      {s && (
        <>
          <div className="my-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
            <StatCard label="নগদ আদায়" value={taka(s.cash_received)} trend={`${s.payments_count.toLocaleString('bn-BD')}টি পেমেন্ট`} />
            <StatCard label="নগদ খরচ" value={taka(s.cash_expenses)} />
            <StatCard label="হাতে থাকার কথা" value={taka(s.expected_cash)} />
          </div>
          {s.closing ? (
            <div className="rounded-lg border border-navy/10 bg-white p-4 text-sm text-navy">
              {s.closing.closed_by} ক্লোজ করেছেন — গণনা <Money value={s.closing.counted_cash} />, পার্থক্য{' '}
              <span className={Number(s.closing.difference) < 0 ? 'text-danger' : ''}>
                <Money value={s.closing.difference} />
              </span>
              {Number(s.expected_cash) !== Number(s.closing.expected_cash) && (
                <p className="mt-1 text-xs text-warning">ক্লোজিংয়ের পরে আরও লেনদেন হয়েছে — অ্যাডমিনকে জানান।</p>
              )}
            </div>
          ) : (
            <form onSubmit={submit} className="flex flex-wrap items-end gap-3 rounded-lg border border-navy/10 bg-white p-4">
              <FormField label="গণনা করা নগদ" required>
                <TextInput type="number" min="0" step="0.01" value={counted} onChange={(e) => setCounted(e.target.value)} required className="w-40" />
              </FormField>
              <FormField label="নোট">
                <TextInput value={note} onChange={(e) => setNote(e.target.value)} maxLength={255} className="w-64" />
              </FormField>
              {diff !== null && (
                <p className={`pb-2 text-sm ${diff < 0 ? 'text-danger' : 'text-navy'}`}>
                  পার্থক্য: {taka(diff.toFixed(2))}
                </p>
              )}
              <Button type="submit" isLoading={close.isPending}>
                ক্লোজ করুন
              </Button>
              {error && <p className="w-full text-xs text-danger">{error}</p>}
            </form>
          )}
        </>
      )}
      <h2 className="mb-2 mt-6 text-sm font-semibold text-navy">আগের ক্লোজিং</h2>
      <DataTable
        columns={[
          { key: 'business_date', label: 'তারিখ', priority: 1, cell: (r) => <DateText value={r.business_date} /> },
          { key: 'cashier', label: 'ক্যাশিয়ার', priority: 2 },
          { key: 'expected_cash', label: 'থাকার কথা', align: 'right', priority: 2, cell: (r) => <Money value={r.expected_cash} /> },
          { key: 'counted_cash', label: 'গণনা', align: 'right', priority: 1, cell: (r) => <Money value={r.counted_cash} /> },
          {
            key: 'difference',
            label: 'পার্থক্য',
            align: 'right',
            priority: 1,
            cell: (r) => <span className={Number(r.difference) < 0 ? 'text-danger' : ''}><Money value={r.difference} /></span>,
          },
          { key: 'note', label: 'নোট', priority: 3, cell: (r) => r.note || '—' },
        ]}
        rows={history.rows}
        isLoading={history.isLoading}
        error={history.error}
        rowKey={(r) => String(r.id)}
        emptyMessage="এখনো কোনো ক্লোজিং নেই"
      />
      <Pagination page={history.page} pageSize={25} count={history.count} onChange={history.setPage} />
    </div>
  );
}
