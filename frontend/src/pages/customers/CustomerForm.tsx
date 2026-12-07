import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import Button from '../../components/ui/Button';
import FormActions from '../../components/ui/FormActions';
import { FormField, TextInput } from '../../components/ui/FormField';
import FormGrid from '../../components/ui/FormGrid';
import ZoneSelect from '../../components/ui/ZoneSelect';
import { ApiError } from '../../api/client';
import LocationFields, { toPayload } from './location/LocationFields';
import { useCreateCustomer } from './useCreateCustomer';

export default function CustomerForm() {
  const navigate = useNavigate();
  const create = useCreateCustomer();
  const [form, setForm] = useState({ customer_code: '', name: '', phone: '', email: '', address: '' });
  const [zone, setZone] = useState<number | null>(null);
  const [location, setLocation] = useState({ latitude: '', longitude: '' });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});
    try {
      const customer = await create.mutateAsync({ ...form, zone, ...toPayload(location) });
      navigate(`/customers/${customer.id}`);
    } catch (err) {
      if (err instanceof ApiError && typeof err.body === 'object' && err.body) {
        setErrors(err.body as Record<string, string>);
      }
    }
  };

  return (
    <form onSubmit={onSubmit} className="max-w-lg rounded-lg border border-navy/10 bg-white p-5">
      <FormGrid>
        <FormField label="গ্রাহক কোড" required error={errors.customer_code}>
          <TextInput value={form.customer_code} onChange={set('customer_code')} required />
        </FormField>
        <FormField label="নাম" required error={errors.name}>
          <TextInput value={form.name} onChange={set('name')} required />
        </FormField>
        <FormField label="ফোন" required error={errors.phone}>
          <TextInput value={form.phone} onChange={set('phone')} required />
        </FormField>
        <FormField label="ইমেইল" error={errors.email}>
          <TextInput type="email" value={form.email} onChange={set('email')} />
        </FormField>
        <div className="sm:col-span-2">
          <FormField label="জোন / এলাকা" error={errors.zone}>
            <ZoneSelect value={zone} onChange={setZone} />
          </FormField>
        </div>
        <div className="sm:col-span-2">
          <FormField label="ঠিকানা" error={errors.address}>
            <TextInput value={form.address} onChange={set('address')} />
          </FormField>
        </div>
        <div className="sm:col-span-2">
          <LocationFields value={location} onChange={setLocation} />
          {errors.non_field_errors && <p className="mt-1 text-sm text-danger">{errors.non_field_errors}</p>}
        </div>
      </FormGrid>
      <FormActions>
        <Button variant="ghost" type="button" onClick={() => navigate('/customers')}>
          বাতিল
        </Button>
        <Button type="submit" isLoading={create.isPending}>
          সেভ করুন
        </Button>
      </FormActions>
    </form>
  );
}
