import { useState } from 'react';
import { useParams } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { ApiError } from '../../api/client';
import { DateText, Money } from '../../components/ui/format';
import { FormField, TextInput } from '../../components/ui/FormField';
import PermissionGate from '../../components/ui/PermissionGate';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import { useToast } from '../../components/ui/Toast';
import { useAddPlanPrice, usePlan } from './usePlan';

export default function PlanDetailPage() {
  const { id = '' } = useParams();
  const { data: plan, isLoading, error } = usePlan(id);
  const addPrice = useAddPlanPrice(id);
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState({ price: '', vat_pct: '0', effective_from: '' });
  const [formError, setFormError] = useState('');
  const toast = useToast();

  if (isLoading) return <Skeleton rows={5} />;
  if (error || !plan) return <ErrorState message="প্ল্যান পাওয়া যায়নি" />;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError('');
    try {
      await addPrice.mutateAsync(form);
      setOpen(false);
      setForm({ price: '', vat_pct: '0', effective_from: '' });
      toast('success', 'নতুন মূল্য যুক্ত হয়েছে');
    } catch (err) {
      setFormError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
      toast('danger', 'মূল্য যুক্ত করা যায়নি');
    }
  };

  return (
    <div>
      <PageHeader
        title={plan.name}
        breadcrumbs={['প্ল্যান']}
        actions={
          <PermissionGate roles={['admin', 'billing']}>
            <Button onClick={() => setOpen(true)}>নতুন মূল্য যুক্ত করুন</Button>
          </PermissionGate>
        }
      />
      <div className="mb-4 flex flex-wrap gap-6 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <div>
          <div className="text-xs text-navy/50">গতি</div>
          <div className="font-medium">{plan.download_kbps}/{plan.upload_kbps} kbps</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">বিলিং টাইপ</div>
          <div className="font-medium">{plan.billing_type}</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">মেয়াদ</div>
          <div className="font-medium">{plan.validity_days} দিন</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">অবস্থা</div>
          <StatusBadge status={plan.is_active ? 'active' : 'suspended'} />
        </div>
      </div>
      <h2 className="mb-2 text-sm font-semibold text-navy">মূল্য ইতিহাস</h2>
      <DataTable
        columns={[
          { key: 'effective_from', label: 'কার্যকর তারিখ', cell: (r) => <DateText value={r.effective_from} /> },
          { key: 'price', label: 'মূল্য', align: 'right', cell: (r) => <Money value={r.price} /> },
          { key: 'vat_pct', label: 'ভ্যাট %', align: 'right' },
        ]}
        rows={plan.prices ?? []}
        isLoading={false}
        error={null}
        rowKey={(r) => r.effective_from}
        emptyMessage="কোনো মূল্য ইতিহাস নেই"
      />
      <Dialog title="নতুন মূল্য যুক্ত করুন" open={open} onClose={() => setOpen(false)}>
        <form onSubmit={submit} className="space-y-3">
          <FormField label="মূল্য" required>
            <TextInput
              type="number"
              step="0.01"
              value={form.price}
              onChange={(e) => setForm((f) => ({ ...f, price: e.target.value }))}
              required
            />
          </FormField>
          <FormField label="ভ্যাট %">
            <TextInput
              type="number"
              step="0.01"
              value={form.vat_pct}
              onChange={(e) => setForm((f) => ({ ...f, vat_pct: e.target.value }))}
            />
          </FormField>
          <FormField label="কার্যকর তারিখ" required>
            <TextInput
              type="date"
              value={form.effective_from}
              onChange={(e) => setForm((f) => ({ ...f, effective_from: e.target.value }))}
              required
            />
          </FormField>
          {formError && <p className="text-xs text-danger">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" type="button" onClick={() => setOpen(false)}>
              বাতিল
            </Button>
            <Button type="submit" isLoading={addPrice.isPending}>
              সেভ করুন
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
