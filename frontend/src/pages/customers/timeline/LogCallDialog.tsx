import { useState } from 'react';

import { ApiError } from '../../../api/client';
import Button from '../../../components/ui/Button';
import Dialog from '../../../components/ui/Dialog';
import { FormField, Select, Textarea, TextInput } from '../../../components/ui/FormField';
import { useToast } from '../../../components/ui/Toast';
import type { CallLog } from '../../../types/crm';
import { useLogCall } from './useTimeline';

export default function LogCallDialog({ customerId, onClose }: { customerId: string; onClose: () => void }) {
  const log = useLogCall();
  const toast = useToast();
  const [direction, setDirection] = useState<CallLog['direction']>('inbound');
  const [summary, setSummary] = useState('');
  const [followUp, setFollowUp] = useState('');
  const [error, setError] = useState('');

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await log.mutateAsync({
        customer: customerId,
        direction,
        summary,
        follow_up_at: followUp ? new Date(followUp).toISOString() : null,
      });
      toast('success', 'কল লগ হয়েছে');
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? JSON.stringify(err.body) : 'ব্যর্থ হয়েছে');
      toast('danger', 'কল লগ করা যায়নি');
    }
  };

  return (
    <Dialog title="কল লগ করুন" open onClose={onClose}>
      <form onSubmit={submit} className="space-y-3">
        <FormField label="ধরন" required>
          <Select value={direction} onChange={(e) => setDirection(e.target.value as CallLog['direction'])}>
            <option value="inbound">ইনকামিং (গ্রাহক কল করেছেন)</option>
            <option value="outbound">আউটগোয়িং (আমরা কল করেছি)</option>
          </Select>
        </FormField>
        <FormField label="কী কথা হয়েছে" required>
          <Textarea value={summary} onChange={(e) => setSummary(e.target.value)} rows={3} required />
        </FormField>
        <FormField label="ফলো-আপ" hint="ঐচ্ছিক — এই সময়ে আপনার ড্যাশবোর্ডে মনে করিয়ে দেবে">
          <TextInput type="datetime-local" value={followUp} onChange={(e) => setFollowUp(e.target.value)} />
        </FormField>
        {error && <p className="text-xs text-danger">{error}</p>}
        <div className="flex justify-end gap-2 pt-2">
          <Button variant="ghost" type="button" onClick={onClose}>
            বাতিল
          </Button>
          <Button type="submit" isLoading={log.isPending}>
            সেভ করুন
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
