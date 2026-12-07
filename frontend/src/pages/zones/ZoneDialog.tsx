import { useEffect, useState } from 'react';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { FormField, Select, TextInput } from '../../components/ui/FormField';
import { useToast } from '../../components/ui/Toast';
import ZoneSelect from '../../components/ui/ZoneSelect';
import { type ZoneInput, ZONE_TYPE_LABEL, useSaveZone } from '../../hooks/useZones';
import type { Zone, ZoneType } from '../../types/admin';

interface Props {
  open: boolean;
  zone: Zone | null; // null = create
  onClose: () => void;
}

const EMPTY: ZoneInput = { name: '', type: 'branch', parent: null };

function firstError(body: unknown): string {
  if (body && typeof body === 'object') {
    const v = Object.values(body as Record<string, unknown>)[0];
    return Array.isArray(v) ? String(v[0]) : String(v);
  }
  return 'সেভ করা যায়নি';
}

export default function ZoneDialog({ open, zone, onClose }: Props) {
  const save = useSaveZone();
  const toast = useToast();
  const [form, setForm] = useState<ZoneInput>(EMPTY);
  const [error, setError] = useState('');

  useEffect(() => {
    if (open) {
      setForm(zone ? { name: zone.name, type: zone.type, parent: zone.parent } : EMPTY);
      setError('');
    }
  }, [open, zone]);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await save.mutateAsync({ ...form, id: zone?.id });
      toast('success', zone ? 'জোন আপডেট হয়েছে' : 'জোন যুক্ত হয়েছে');
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? firstError(err.body) : 'সেভ করা যায়নি');
    }
  };

  return (
    <Dialog title={zone ? 'জোন সম্পাদনা' : 'নতুন জোন'} open={open} onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <FormField label="নাম" required>
          <TextInput value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
        </FormField>
        <FormField label="ধরন" required hint="ব্রাঞ্চের নিচে POP/এলাকা, POP-এর নিচে এলাকা">
          <Select value={form.type} onChange={(e) => setForm((f) => ({ ...f, type: e.target.value as ZoneType }))}>
            {(Object.keys(ZONE_TYPE_LABEL) as ZoneType[]).map((t) => (
              <option key={t} value={t}>
                {ZONE_TYPE_LABEL[t]}
              </option>
            ))}
          </Select>
        </FormField>
        <FormField label="যার অধীনে">
          <ZoneSelect
            value={form.parent}
            onChange={(parent) => setForm((f) => ({ ...f, parent }))}
            emptyLabel="শীর্ষ স্তর"
            excludeId={zone?.id}
          />
        </FormField>
        {error && <p className="text-sm text-danger">{error}</p>}
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="ghost" type="button" onClick={onClose}>
            বাতিল
          </Button>
          <Button type="submit" isLoading={save.isPending}>
            সেভ করুন
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
