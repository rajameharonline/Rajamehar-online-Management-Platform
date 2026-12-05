import { useState } from 'react';

import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { ApiError } from '../../api/client';
import { DateText, Money } from '../../components/ui/format';
import { FormField, Select, Textarea, TextInput } from '../../components/ui/FormField';
import PermissionGate from '../../components/ui/PermissionGate';
import { useToast } from '../../components/ui/Toast';
import type { AdjustmentKind } from '../../types';
import { useAdjustments, useApproveAdjustment, useCreateAdjustment } from './useAdjustments';

const KINDS: { value: AdjustmentKind; label: string }[] = [
  { value: 'discount', label: 'ছাড় (discount)' },
  { value: 'credit_note', label: 'ক্রেডিট নোট' },
  { value: 'late_fee', label: 'বিলম্ব ফি (late fee)' },
  { value: 'waiver', label: 'মওকুফ (waiver)' },
];

export default function AdjustmentsSection({ invoiceId }: { invoiceId: string }) {
  const { data: adjustments } = useAdjustments(invoiceId);
  const create = useCreateAdjustment(invoiceId);
  const approve = useApproveAdjustment(invoiceId);
  const toast = useToast();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ kind: 'discount' as AdjustmentKind, amount: '', reason: '' });
  const [formError, setFormError] = useState('');

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    try {
      await create.mutateAsync(form);
      setOpen(false);
      setForm({ kind: 'discount', amount: '', reason: '' });
      toast('success', 'সমন্বয়ের প্রস্তাব জমা হয়েছে, অনুমোদনের অপেক্ষায়');
    } catch (err) {
      setFormError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
    }
  };

  return (
    <div className="mt-6">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-sm font-semibold text-navy">সমন্বয় (Adjustments)</h2>
        <PermissionGate roles={['admin', 'billing']}>
          <Button variant="ghost" onClick={() => setOpen(true)}>
            নতুন সমন্বয়
          </Button>
        </PermissionGate>
      </div>
      {!adjustments?.length ? (
        <p className="text-sm text-navy/50">কোনো সমন্বয় নেই</p>
      ) : (
        <div className="flex flex-col gap-2">
          {adjustments.map((a) => (
            <div
              key={a.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-navy/10 bg-white p-3 text-sm"
            >
              <div>
                <span className="font-medium">{KINDS.find((k) => k.value === a.kind)?.label ?? a.kind}</span>
                <span className="ml-2 text-navy/50">{a.reason}</span>
              </div>
              <div className="flex items-center gap-3">
                <Money value={a.amount} />
                {a.approved_by ? (
                  <span className="text-xs text-success-text">
                    অনুমোদিত: {a.approved_by} (<DateText value={a.approved_at ?? ''} />)
                  </span>
                ) : (
                  <PermissionGate roles={['admin']}>
                    <Button
                      variant="ghost"
                      isLoading={approve.isPending}
                      onClick={() =>
                        approve.mutate(a.id, {
                          onSuccess: () => toast('success', 'সমন্বয় অনুমোদিত হয়েছে'),
                          onError: () => toast('danger', 'অনুমোদন ব্যর্থ হয়েছে'),
                        })
                      }
                    >
                      অনুমোদন করুন
                    </Button>
                  </PermissionGate>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
      <Dialog title="নতুন সমন্বয়" open={open} onClose={() => setOpen(false)}>
        <form onSubmit={submit} className="space-y-3">
          <FormField label="ধরন" required>
            <Select value={form.kind} onChange={(e) => setForm((f) => ({ ...f, kind: e.target.value as AdjustmentKind }))}>
              {KINDS.map((k) => (
                <option key={k.value} value={k.value}>
                  {k.label}
                </option>
              ))}
            </Select>
          </FormField>
          <FormField label="পরিমাণ" required>
            <TextInput
              type="number"
              step="0.01"
              min="0.01"
              value={form.amount}
              onChange={(e) => setForm((f) => ({ ...f, amount: e.target.value }))}
              required
            />
          </FormField>
          <FormField label="কারণ" required>
            <Textarea
              rows={3}
              value={form.reason}
              onChange={(e) => setForm((f) => ({ ...f, reason: e.target.value }))}
              required
            />
          </FormField>
          {formError && <p className="text-xs text-danger">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" type="button" onClick={() => setOpen(false)}>
              বাতিল
            </Button>
            <Button type="submit" isLoading={create.isPending}>
              জমা দিন
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
