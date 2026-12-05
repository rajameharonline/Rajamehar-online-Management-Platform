import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import FormActions from '../../components/ui/FormActions';
import { FormField, Select, TextInput } from '../../components/ui/FormField';
import FormGrid from '../../components/ui/FormGrid';
import type { Plan } from '../../types';
import { useCreatePlan } from './usePlan';

export default function PlanForm() {
  const navigate = useNavigate();
  const create = useCreatePlan();
  const [form, setForm] = useState({
    name: '',
    download_kbps: '',
    upload_kbps: '',
    billing_type: 'postpaid' as Plan['billing_type'],
    validity_days: '30',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});
    try {
      const plan = await create.mutateAsync({
        name: form.name,
        download_kbps: Number(form.download_kbps),
        upload_kbps: Number(form.upload_kbps),
        billing_type: form.billing_type,
        validity_days: Number(form.validity_days),
      });
      navigate(`/plans/${plan.id}`);
    } catch (err) {
      if (err instanceof ApiError && typeof err.body === 'object' && err.body) {
        setErrors(err.body as Record<string, string>);
      }
    }
  };

  return (
    <form onSubmit={onSubmit} className="max-w-lg rounded-lg border border-navy/10 bg-white p-5">
      <FormGrid>
        <FormField label="নাম" required error={errors.name}>
          <TextInput value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
        </FormField>
        <FormField label="বিলিং টাইপ" required error={errors.billing_type}>
          <Select
            value={form.billing_type}
            onChange={(e) => setForm((f) => ({ ...f, billing_type: e.target.value as Plan['billing_type'] }))}
          >
            <option value="postpaid">postpaid</option>
            <option value="prepaid">prepaid</option>
          </Select>
        </FormField>
        <FormField label="ডাউনলোড (kbps)" required error={errors.download_kbps}>
          <TextInput
            type="number"
            min={1}
            value={form.download_kbps}
            onChange={(e) => setForm((f) => ({ ...f, download_kbps: e.target.value }))}
            required
          />
        </FormField>
        <FormField label="আপলোড (kbps)" required error={errors.upload_kbps}>
          <TextInput
            type="number"
            min={1}
            value={form.upload_kbps}
            onChange={(e) => setForm((f) => ({ ...f, upload_kbps: e.target.value }))}
            required
          />
        </FormField>
        <FormField label="মেয়াদ (দিন)" required error={errors.validity_days}>
          <TextInput
            type="number"
            min={1}
            value={form.validity_days}
            onChange={(e) => setForm((f) => ({ ...f, validity_days: e.target.value }))}
            required
          />
        </FormField>
      </FormGrid>
      <FormActions>
        <Button variant="ghost" type="button" onClick={() => navigate('/plans')}>
          বাতিল
        </Button>
        <Button type="submit" isLoading={create.isPending}>
          সেভ করুন
        </Button>
      </FormActions>
    </form>
  );
}
