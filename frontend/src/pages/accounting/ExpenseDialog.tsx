import { useState } from 'react';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { FormField, Select, TextInput } from '../../components/ui/FormField';
import { useToast } from '../../components/ui/Toast';
import type { PaidVia } from '../../types/accounting';
import { PAID_VIA_LABEL, todayIso, useCreateExpense, useExpenseCategories } from './useAccounting';

/** New expense. One Idempotency-Key per dialog, so a retried submit never books it twice. */
export default function ExpenseDialog({ onClose }: { onClose: () => void }) {
  const cats = useExpenseCategories();
  const create = useCreateExpense();
  const toast = useToast();
  const [key] = useState(() => crypto.randomUUID());
  const [f, setF] = useState({ category: '', amount: '', spent_on: todayIso(), paid_via: 'cash' as PaidVia, vendor: '', note: '' });
  const [error, setError] = useState('');
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF((x) => ({ ...x, [k]: e.target.value }));

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await create.mutateAsync({ ...f, category: Number(f.category), key });
      toast('success', 'খরচ যুক্ত হয়েছে');
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
      toast('danger', 'খরচ যুক্ত করা যায়নি');
    }
  };

  return (
    <Dialog title="নতুন খরচ" open onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <FormField label="খাত" required>
          <Select value={f.category} onChange={set('category')} required>
            <option value="">— বাছাই করুন —</option>
            {(cats.data ?? []).filter((c) => c.is_active).map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label="টাকা" required>
          <TextInput type="number" min="0.01" step="0.01" value={f.amount} onChange={set('amount')} required />
        </FormField>
        <FormField label="তারিখ" required>
          <TextInput type="date" max={todayIso()} value={f.spent_on} onChange={set('spent_on')} required />
        </FormField>
        <FormField label="পরিশোধ মাধ্যম" required>
          <Select value={f.paid_via} onChange={set('paid_via')}>
            {(Object.keys(PAID_VIA_LABEL) as PaidVia[]).map((k) => (
              <option key={k} value={k}>
                {PAID_VIA_LABEL[k]}
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label="কাকে / কোথায়">
          <TextInput value={f.vendor} onChange={set('vendor')} maxLength={120} />
        </FormField>
        <FormField label="নোট">
          <TextInput value={f.note} onChange={set('note')} maxLength={255} />
        </FormField>
        {error && <p className="text-xs text-danger">{error}</p>}
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="ghost" type="button" onClick={onClose}>
            বাতিল
          </Button>
          <Button type="submit" isLoading={create.isPending}>
            সেভ করুন
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
