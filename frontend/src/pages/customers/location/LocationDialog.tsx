import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';

import { api, ApiError } from '../../../api/client';
import Button from '../../../components/ui/Button';
import Dialog from '../../../components/ui/Dialog';
import { useToast } from '../../../components/ui/Toast';
import type { Customer } from '../../../types';
import LocationFields, { toPayload } from './LocationFields';

export default function LocationDialog({ customer }: { customer: Customer }) {
  const [open, setOpen] = useState(false);
  const [value, setValue] = useState({
    latitude: customer.latitude ?? '',
    longitude: customer.longitude ?? '',
  });
  const [error, setError] = useState('');
  const toast = useToast();
  const qc = useQueryClient();
  const save = useMutation({
    mutationFn: () =>
      api<Customer>(`/customers/${customer.id}/`, {
        method: 'PATCH',
        body: toPayload(value),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['customer', customer.id] });
      toast('success', 'লোকেশন সেভ হয়েছে');
      setOpen(false);
    },
    onError: (e) =>
      setError(
        e instanceof ApiError && e.status === 400 ? 'অক্ষাংশ ও দ্রাঘিমাংশ দুটোই সঠিকভাবে দিন' : 'সেভ করা যায়নি',
      ),
  });

  return (
    <>
      <Button variant="secondary" onClick={() => setOpen(true)}>
        লোকেশন {customer.latitude ? 'বদলান' : 'সেট করুন'}
      </Button>
      <Dialog open={open} onClose={() => setOpen(false)} title="গ্রাহকের লোকেশন">
        <div className="space-y-3">
          <LocationFields value={value} onChange={setValue} />
          {error && <p className="text-sm text-danger">{error}</p>}
          <div className="flex justify-end">
            <Button isLoading={save.isPending} onClick={() => save.mutate()}>
              সেভ করুন
            </Button>
          </div>
        </div>
      </Dialog>
    </>
  );
}
