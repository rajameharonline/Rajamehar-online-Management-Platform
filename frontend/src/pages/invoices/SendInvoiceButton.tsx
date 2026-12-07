import { useMutation, useQueryClient } from '@tanstack/react-query';

import { ApiError, api } from '../../api/client';
import Button from '../../components/ui/Button';
import { useToast } from '../../components/ui/Toast';

/** Re-send the invoice notice to the customer (email now; SMS once a provider exists). */
export default function SendInvoiceButton({ invoiceId }: { invoiceId: string }) {
  const qc = useQueryClient();
  const toast = useToast();
  const send = useMutation({
    mutationFn: () => api<{ queued: number }>(`/billing/invoices/${invoiceId}/notify/`, { method: 'POST' }),
    onSuccess: () => {
      toast('success', 'গ্রাহককে বিল পাঠানো হয়েছে');
      qc.invalidateQueries({ queryKey: ['messages'] });
    },
    onError: (err) => toast('danger', err instanceof ApiError && err.status === 409 ? err.message : 'পাঠানো যায়নি'),
  });
  return (
    <Button variant="secondary" isLoading={send.isPending} onClick={() => send.mutate()}>
      গ্রাহককে পাঠান
    </Button>
  );
}
