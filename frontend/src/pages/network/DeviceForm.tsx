import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import FormActions from '../../components/ui/FormActions';
import { FormField, Select, TextInput } from '../../components/ui/FormField';
import FormGrid from '../../components/ui/FormGrid';
import type { Device } from '../../types';
import { useCreateDevice, useCredentials } from './useDevice';

const TYPES: Device['type'][] = ['mikrotik', 'olt', 'router', 'switch'];

export default function DeviceForm() {
  const navigate = useNavigate();
  const { data: credentials } = useCredentials();
  const create = useCreateDevice();
  const [form, setForm] = useState({
    type: 'mikrotik' as Device['type'],
    name: '',
    mgmt_ip: '',
    vendor: '',
    model: '',
    credential: '',
    radius_credential: '',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});
    try {
      const device = await create.mutateAsync({
        type: form.type,
        name: form.name,
        mgmt_ip: form.mgmt_ip,
        vendor: form.vendor,
        model: form.model,
        credential: form.credential ? Number(form.credential) : null,
        radius_credential: form.radius_credential ? Number(form.radius_credential) : null,
      });
      navigate(`/network/devices/${device.id}`);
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
        <FormField label="ধরন" required error={errors.type}>
          <Select value={form.type} onChange={(e) => setForm((f) => ({ ...f, type: e.target.value as Device['type'] }))}>
            {TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label="ম্যানেজমেন্ট IP" required error={errors.mgmt_ip}>
          <TextInput value={form.mgmt_ip} onChange={(e) => setForm((f) => ({ ...f, mgmt_ip: e.target.value }))} required />
        </FormField>
        <FormField label="ভেন্ডর" error={errors.vendor}>
          <TextInput value={form.vendor} onChange={(e) => setForm((f) => ({ ...f, vendor: e.target.value }))} />
        </FormField>
        <FormField label="মডেল" error={errors.model}>
          <TextInput value={form.model} onChange={(e) => setForm((f) => ({ ...f, model: e.target.value }))} />
        </FormField>
        <FormField label="ক্রেডেনশিয়াল" error={errors.credential}>
          <Select value={form.credential} onChange={(e) => setForm((f) => ({ ...f, credential: e.target.value }))}>
            <option value="">নেই</option>
            {credentials
              ?.filter((c) => c.kind !== 'radius')
              .map((c) => (
                <option key={c.id} value={c.id}>
                  {c.vault_key} ({c.kind})
                </option>
              ))}
          </Select>
        </FormField>
        <FormField label="RADIUS ক্রেডেনশিয়াল" error={errors.radius_credential}>
          <Select
            value={form.radius_credential}
            onChange={(e) => setForm((f) => ({ ...f, radius_credential: e.target.value }))}
          >
            <option value="">নেই</option>
            {credentials
              ?.filter((c) => c.kind === 'radius')
              .map((c) => (
                <option key={c.id} value={c.id}>
                  {c.vault_key}
                </option>
              ))}
          </Select>
        </FormField>
      </FormGrid>
      <FormActions>
        <Button variant="ghost" type="button" onClick={() => navigate('/network/devices')}>
          বাতিল
        </Button>
        <Button type="submit" isLoading={create.isPending}>
          সেভ করুন
        </Button>
      </FormActions>
    </form>
  );
}
