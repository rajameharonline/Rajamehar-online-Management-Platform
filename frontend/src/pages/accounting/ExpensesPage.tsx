import { useState } from 'react';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import Button from '../../components/ui/Button';
import { FormField, TextInput } from '../../components/ui/FormField';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import Tabs from '../../components/ui/Tabs';
import { useToast } from '../../components/ui/Toast';
import { DateText, Money } from '../../components/ui/format';
import Dialog from '../../components/ui/Dialog';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Expense } from '../../types/accounting';
import ExpenseDialog from './ExpenseDialog';
import { PAID_VIA_LABEL, useVoidExpense } from './useAccounting';

/** Expenses (PRD §4.2 P1). Never edited or deleted: an admin voids a wrong entry with a reason. */
export default function ExpensesPage() {
  const [tab, setTab] = useState('active');
  const [adding, setAdding] = useState(false);
  const [voiding, setVoiding] = useState<Expense | null>(null);
  const [reason, setReason] = useState('');
  const voidExp = useVoidExpense();
  const toast = useToast();
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<Expense>(
    'expenses',
    '/accounting/expenses/',
    tab === 'voided' ? { voided: 'true' } : {},
  );

  const confirmVoid = () =>
    voiding &&
    voidExp.mutate(
      { id: voiding.id, reason },
      {
        onSuccess: () => {
          toast('success', 'খরচ বাতিল হয়েছে');
          setVoiding(null);
          setReason('');
        },
        onError: () => toast('danger', 'বাতিল করা যায়নি (সেদিনের ক্যাশ ক্লোজ হয়ে থাকতে পারে)'),
      },
    );

  return (
    <div>
      <PageHeader
        title="খরচ"
        actions={
          <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => setAdding(true)}>
            নতুন খরচ
          </Button>
        }
      />
      <Tabs items={[{ value: 'active', label: 'চলতি' }, { value: 'voided', label: 'বাতিলসহ সব' }]} value={tab} onChange={setTab} />
      <DataTable
        columns={[
          { key: 'spent_on', label: 'তারিখ', priority: 1, cell: (r) => <DateText value={r.spent_on} /> },
          { key: 'category_name', label: 'খাত', priority: 1 },
          { key: 'amount', label: 'টাকা', align: 'right', priority: 1, cell: (r) => <Money value={r.amount} /> },
          { key: 'paid_via', label: 'মাধ্যম', priority: 2, cell: (r) => PAID_VIA_LABEL[r.paid_via] },
          { key: 'vendor', label: 'কাকে', priority: 3, cell: (r) => r.vendor || '—' },
          { key: 'created_by', label: 'এন্ট্রি', priority: 3 },
          {
            key: 'actions',
            label: '',
            priority: 2,
            cell: (r) =>
              r.voided_at ? (
                <span className="text-xs text-danger">বাতিল: {r.void_reason}</span>
              ) : (
                <PermissionGate roles={['admin']}>
                  <Button variant="ghost" onClick={() => setVoiding(r)}>
                    বাতিল করুন
                  </Button>
                </PermissionGate>
              ),
          },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো খরচ নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
      {adding && <ExpenseDialog onClose={() => setAdding(false)} />}
      <Dialog title="খরচ বাতিল" open={voiding !== null} onClose={() => setVoiding(null)}>
        <div className="space-y-3">
          <FormField label="কারণ" required>
            <TextInput value={reason} onChange={(e) => setReason(e.target.value)} maxLength={255} />
          </FormField>
          <div className="flex justify-end gap-2">
            <Button variant="ghost" onClick={() => setVoiding(null)}>
              ফিরে যান
            </Button>
            <Button variant="danger" disabled={!reason.trim()} isLoading={voidExp.isPending} onClick={confirmVoid}>
              বাতিল নিশ্চিত করুন
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
