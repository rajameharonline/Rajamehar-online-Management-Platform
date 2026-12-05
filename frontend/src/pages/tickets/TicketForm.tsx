import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import CustomerPicker from '../../components/ui/CustomerPicker';
import FormActions from '../../components/ui/FormActions';
import { FormField, Select, Textarea } from '../../components/ui/FormField';
import FormGrid from '../../components/ui/FormGrid';
import { useTicketCategories } from '../../hooks/useTicketCategories';
import type { Customer, TicketPriority } from '../../types';
import { useCreateTicket } from './useCreateTicket';

const PRIORITIES: TicketPriority[] = ['low', 'medium', 'high', 'critical'];

export default function TicketForm() {
  const navigate = useNavigate();
  const { data: categories } = useTicketCategories();
  const create = useCreateTicket();
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [form, setForm] = useState({ category: '', priority: 'medium' as TicketPriority, body: '' });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});
    if (!customer) {
      setErrors({ customer: 'গ্রাহক নির্বাচন করুন' });
      return;
    }
    try {
      const ticket = await create.mutateAsync({
        customer: customer.id,
        category: Number(form.category),
        priority: form.priority,
        body: form.body,
      });
      navigate(`/tickets/${ticket.id}`);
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
        <FormField label="বিভাগ" required error={errors.category}>
          <Select value={form.category} onChange={(e) => setForm((f) => ({ ...f, category: e.target.value }))} required>
            <option value="">নির্বাচন করুন</option>
            {categories?.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label="অগ্রাধিকার" required error={errors.priority}>
          <Select
            value={form.priority}
            onChange={(e) => setForm((f) => ({ ...f, priority: e.target.value as TicketPriority }))}
            required
          >
            {PRIORITIES.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </Select>
        </FormField>
        <div className="sm:col-span-2">
          <FormField label="বিবরণ" error={errors.body}>
            <Textarea rows={4} value={form.body} onChange={(e) => setForm((f) => ({ ...f, body: e.target.value }))} />
          </FormField>
        </div>
      </FormGrid>
      <FormActions>
        <Button variant="ghost" type="button" onClick={() => navigate('/tickets')}>
          বাতিল
        </Button>
        <Button type="submit" isLoading={create.isPending}>
          সেভ করুন
        </Button>
      </FormActions>
    </form>
  );
}
