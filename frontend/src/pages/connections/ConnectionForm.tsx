import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import Button from '../../components/ui/Button';
import CustomerPicker from '../../components/ui/CustomerPicker';
import FormActions from '../../components/ui/FormActions';
import { FormField, Select, TextInput } from '../../components/ui/FormField';
import FormGrid from '../../components/ui/FormGrid';
import { ApiError } from '../../api/client';
import { usePlans } from '../../hooks/usePlans';
import type { Customer } from '../../types';
import { useCreateConnection } from './useCreateConnection';

export default function ConnectionForm() {
  const navigate = useNavigate();
  const { data: plans } = usePlans();
  const create = useCreateConnection();
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [form, setForm] = useState({
    plan: '',
    type: 'pppoe' as const,
    pppoe_username: '',
    pppoe_password: '',
    billing_day: '1',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});
    if (!customer) {
      setErrors({ customer: 'গ্রাহক নির্বাচন করুন' });
      return;
    }
    try {
      const conn = await create.mutateAsync({
        customer: customer.id,
        plan: Number(form.plan),
        type: form.type,
        pppoe_username: form.pppoe_username,
        pppoe_password: form.pppoe_password || undefined,
        billing_day: Number(form.billing_day),
      });
      navigate(`/connections/${conn.id}`);
    } catch (err) {
      if (err instanceof ApiError && typeof err.body === 'object' && err.body) {
        setErrors(err.body as Record<string, string>);
      }
    }
  };

  return (
    <form onSubmit={onSubmit} className="max-w-lg rounded-lg border border-navy/10 bg-white p-5">
      <div className="mb-4">
        <FormField label="গ্রাহক" required error={errors.customer}>
          <CustomerPicker value={customer} onChange={setCustomer} />
        </FormField>
      </div>
      <FormGrid>
        <FormField label="প্ল্যান" required error={errors.plan}>
          <Select value={form.plan} onChange={(e) => setForm((f) => ({ ...f, plan: e.target.value }))} required>
            <option value="">নির্বাচন করুন</option>
            {plans?.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} ({p.download_kbps}/{p.upload_kbps} kbps)
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label="বিলিং দিন (১-২৮)" required error={errors.billing_day}>
          <TextInput
            type="number"
            min={1}
            max={28}
            value={form.billing_day}
            onChange={(e) => setForm((f) => ({ ...f, billing_day: e.target.value }))}
            required
          />
        </FormField>
        <FormField label="PPPoE ইউজারনেম" required error={errors.pppoe_username}>
          <TextInput
            value={form.pppoe_username}
            onChange={(e) => setForm((f) => ({ ...f, pppoe_username: e.target.value }))}
            required
          />
        </FormField>
        <FormField label="PPPoE পাসওয়ার্ড" hint="ফাঁকা রাখলে স্বয়ংক্রিয়ভাবে তৈরি হবে" error={errors.pppoe_password}>
          <TextInput
            value={form.pppoe_password}
            onChange={(e) => setForm((f) => ({ ...f, pppoe_password: e.target.value }))}
          />
        </FormField>
      </FormGrid>
      <FormActions>
        <Button variant="ghost" type="button" onClick={() => navigate('/connections')}>
          বাতিল
        </Button>
        <Button type="submit" isLoading={create.isPending}>
          সেভ করুন
        </Button>
      </FormActions>
    </form>
  );
}
