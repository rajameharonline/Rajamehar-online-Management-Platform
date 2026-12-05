import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { PayLink } from '../../types';

export function usePayLinks(invoiceId: string) {
  return useQuery({
    queryKey: ['pay-links', invoiceId],
    queryFn: () => api<PayLink[]>(`/payments/pay-links/?invoice=${invoiceId}`),
    enabled: !!invoiceId,
  });
}

export function useCreatePayLink(invoiceId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: () => api<PayLink>('/payments/pay-links/', { method: 'POST', body: { invoice: invoiceId } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['pay-links', invoiceId] }),
  });
}

export function useRevokePayLink(invoiceId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api<PayLink>(`/payments/pay-links/${id}/revoke/`, { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['pay-links', invoiceId] }),
  });
}
