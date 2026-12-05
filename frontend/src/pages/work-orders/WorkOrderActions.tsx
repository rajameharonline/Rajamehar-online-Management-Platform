import { useState } from 'react';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import Dialog from '../../components/ui/Dialog';
import { FormField, Select, Textarea, TextInput } from '../../components/ui/FormField';
import PermissionGate from '../../components/ui/PermissionGate';
import { useToast } from '../../components/ui/Toast';
import type { WorkOrder } from '../../types/crm';
import { useTechnicians, useWorkOrderAction } from './useWorkOrders';

type Mode = 'assign' | 'complete' | 'cancel' | null;
const OFFICE = ['admin', 'support', 'noc'] as const;

/** Assign/schedule (office), start + complete (technician or office), cancel (office). */
export default function WorkOrderActions({ wo }: { wo: WorkOrder }) {
  const act = useWorkOrderAction(wo.id);
  const toast = useToast();
  const [mode, setMode] = useState<Mode>(null);
  const [form, setForm] = useState({ technician: wo.technician ?? '', at: '', result: '', onu: '', reason: '' });
  const [error, setError] = useState('');
  const techs = useTechnicians(mode === 'assign');
  const set = (k: keyof typeof form) => (e: { target: { value: string } }) =>
    setForm((f) => ({ ...f, [k]: e.target.value }));

  const run = async (body: Parameters<typeof act.mutateAsync>[0], ok: string) => {
    setError('');
    try {
      await act.mutateAsync(body);
      toast('success', ok);
      setMode(null);
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
      toast('danger', 'কাজটি করা যায়নি');
    }
  };
  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (mode === 'assign')
      run({ action: 'assign', technician: form.technician, scheduled_at: new Date(form.at).toISOString() }, 'নির্ধারিত হয়েছে');
    if (mode === 'complete') run({ action: 'complete', result: form.result, onu_serial: form.onu }, 'কাজ সম্পন্ন');
    if (mode === 'cancel') run({ action: 'cancel', reason: form.reason }, 'বাতিল হয়েছে');
  };
  const isOpen = ['pending', 'scheduled', 'in_progress'].includes(wo.status);

  return (
    <div className="flex flex-wrap gap-2">
      {['pending', 'scheduled'].includes(wo.status) && (
        <PermissionGate roles={[...OFFICE]}>
          <Button variant="secondary" onClick={() => setMode('assign')}>
            {wo.technician ? 'পুনঃনির্ধারণ' : 'টেকনিশিয়ান নির্ধারণ'}
          </Button>
        </PermissionGate>
      )}
      {wo.status === 'scheduled' && (
        <Button isLoading={act.isPending && mode === null} onClick={() => run({ action: 'start' }, 'কাজ শুরু হয়েছে')}>
          কাজ শুরু
        </Button>
      )}
      {wo.status === 'in_progress' && <Button onClick={() => setMode('complete')}>সম্পন্ন করুন</Button>}
      {isOpen && (
        <PermissionGate roles={[...OFFICE]}>
          <Button variant="danger" onClick={() => setMode('cancel')}>
            বাতিল
          </Button>
        </PermissionGate>
      )}
      <Dialog
        title={mode === 'assign' ? 'টেকনিশিয়ান ও সময়' : mode === 'complete' ? 'কাজের ফলাফল' : 'বাতিলের কারণ'}
        open={mode !== null}
        onClose={() => setMode(null)}
      >
        <form onSubmit={submit} className="space-y-3">
          {mode === 'assign' && (
            <>
              <FormField label="টেকনিশিয়ান" required>
                <Select value={form.technician} onChange={set('technician')} required>
                  <option value="">— বাছাই করুন —</option>
                  {(techs.data ?? []).map((t) => (
                    <option key={t.username} value={t.username}>
                      {[t.first_name, t.last_name].filter(Boolean).join(' ') || t.username}
                    </option>
                  ))}
                </Select>
              </FormField>
              <FormField label="সময়" required>
                <TextInput type="datetime-local" value={form.at} onChange={set('at')} required />
              </FormField>
            </>
          )}
          {mode === 'complete' && (
            <>
              <FormField label="কী করা হয়েছে" required>
                <Textarea value={form.result} onChange={set('result')} rows={3} required />
              </FormField>
              {wo.connection && wo.kind !== 'survey' && (
                <FormField label="ONU সিরিয়াল" hint="নতুন/বদলানো ONU হলে — শুধু খালি ONU এই সংযোগে যুক্ত হবে">
                  <TextInput value={form.onu} onChange={set('onu')} />
                </FormField>
              )}
            </>
          )}
          {mode === 'cancel' && (
            <FormField label="কারণ" required>
              <TextInput value={form.reason} onChange={set('reason')} maxLength={255} required />
            </FormField>
          )}
          {error && <p className="text-xs text-danger">{error}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" type="button" onClick={() => setMode(null)}>
              ফিরে যান
            </Button>
            <Button type="submit" variant={mode === 'cancel' ? 'danger' : 'primary'} isLoading={act.isPending}>
              নিশ্চিত করুন
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
