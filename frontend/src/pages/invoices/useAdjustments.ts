import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Adjustment, AdjustmentKind } from '../../types';

export function useAdjustments(invoiceId: string) {
  return useQuery({
    queryKey: ['adjustments', invoiceId],
    queryFn: () =>
      api<{ results: Adjustment[] }>(`/billing/adjustments/?invoice=${invoiceId}`).then((r) => r.results),
    enabled: !!invoiceId,
  });
}

export function useCreateAdjustment(invoiceId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { kind: AdjustmentKind; amount: string; reason: string }) =>
      api<Adjustment>('/billing/adjustments/', { method: 'POST', body: { invoice: invoiceId, ...data } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['adjustments', invoiceId] }),
  });
}

export function useApproveAdjustment(invoiceId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api<Adjustment>(`/billing/adjustments/${id}/approve/`, { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['adjustments', invoiceId] }),
  });
}
