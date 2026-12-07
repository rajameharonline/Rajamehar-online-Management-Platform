import { useState } from 'react';

import Button from '../../../components/ui/Button';
import Dialog from '../../../components/ui/Dialog';
import { Money } from '../../../components/ui/format';
import { FormField, Select, TextInput } from '../../../components/ui/FormField';
import { useToast } from '../../../components/ui/Toast';
import { usePlans } from '../../../hooks/usePlans';
import { useChangePlan, usePlanQuote } from './usePlanChange';

interface Props {
  connectionId: string;
  currentPlan: number;
}

/** Plan upgrade/downgrade with a server-computed pro-rata preview (PRD §4.1). */
export default function ChangePlanDialog({ connectionId, currentPlan }: Props) {
  const [open, setOpen] = useState(false);
  const [planId, setPlanId] = useState<number | null>(null);
  const [reason, setReason] = useState('');
  const plans = usePlans();
  const quote = usePlanQuote(connectionId, planId);
  const change = useChangePlan(connectionId);
  const toast = useToast();

  const close = () => {
    setOpen(false);
    setPlanId(null);
    setReason('');
  };
  const submit = () => {
    if (planId === null || !reason.trim()) return;
    change.mutate(
      { plan: planId, reason },
      {
        onSuccess: (c) => {
          toast('success', c.invoice_no ? `প্ল্যান বদলেছে — প্রো-রেটা বিল ${c.invoice_no}` : 'প্ল্যান বদলেছে');
          close();
        },
        onError: () => toast('danger', 'প্ল্যান পরিবর্তন ব্যর্থ হয়েছে'),
      },
    );
  };
  const q = quote.data;
  const total = q ? Number(q.total) : 0;

  return (
    <>
      <Button variant="secondary" onClick={() => setOpen(true)}>
        প্ল্যান পরিবর্তন
      </Button>
      <Dialog open={open} onClose={close} title="প্ল্যান পরিবর্তন">
        <div className="space-y-3 text-sm">
          <FormField label="নতুন প্ল্যান" required>
            <Select value={planId ?? ''} onChange={(e) => setPlanId(e.target.value ? Number(e.target.value) : null)}>
              <option value="">বেছে নিন</option>
              {(plans.data ?? [])
                .filter((p) => p.id !== currentPlan)
                .map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
            </Select>
          </FormField>
          {quote.isError && <p className="text-danger">এই প্ল্যানে আজকের কোনো মূল্য নেই</p>}
          {q && (
            <div className="rounded-md border border-navy/10 p-3">
              {!q.billed_this_month ? (
                <p>এ মাসের বিল এখনো হয়নি — কোনো প্রো-রেটা নেই, পরের বিল নতুন প্ল্যানে হবে।</p>
              ) : (
                <>
                  <p className="text-navy/70">
                    মাসের বাকি {q.days_remaining}/{q.days_in_month} দিন · ভ্যাট সহ পার্থক্য
                  </p>
                  <p className="mt-1 text-base font-semibold">
                    <Money value={Math.abs(total)} />{' '}
                    {total > 0 ? 'নতুন প্রো-রেটা বিল হবে' : total < 0 ? 'ক্রেডিট নোট (অ্যাডমিন অনুমোদনের পর)' : 'কোনো পার্থক্য নেই'}
                  </p>
                </>
              )}
            </div>
          )}
          <FormField label="কারণ" required>
            <TextInput value={reason} onChange={(e) => setReason(e.target.value)} />
          </FormField>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={close}>
              বাতিল
            </Button>
            <Button disabled={!q || !reason.trim()} isLoading={change.isPending} onClick={submit}>
              নিশ্চিত করুন
            </Button>
          </div>
        </div>
      </Dialog>
    </>
  );
}
