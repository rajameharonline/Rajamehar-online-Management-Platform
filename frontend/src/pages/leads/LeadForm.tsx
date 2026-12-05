import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import FormActions from '../../components/ui/FormActions';
import { FormField, TextInput } from '../../components/ui/FormField';
import FormGrid from '../../components/ui/FormGrid';
import { useCreateLead } from './useLead';

export default function LeadForm() {
  const navigate = useNavigate();
  const create = useCreateLead();
  const [form, setForm] = useState({ name: '', phone: '', source: '' });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});
    try {
      const lead = await create.mutateAsync(form);
      navigate(`/leads/${lead.id}`);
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
        <FormField label="ফোন" required error={errors.phone}>
          <TextInput value={form.phone} onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))} required />
        </FormField>
        <FormField label="উৎস" error={errors.source}>
          <TextInput value={form.source} onChange={(e) => setForm((f) => ({ ...f, source: e.target.value }))} />
        </FormField>
      </FormGrid>
      <FormActions>
        <Button variant="ghost" type="button" onClick={() => navigate('/leads')}>
          বাতিল
        </Button>
        <Button type="submit" isLoading={create.isPending}>
          সেভ করুন
        </Button>
      </FormActions>
    </form>
  );
}
