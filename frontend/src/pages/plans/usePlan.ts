import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Plan, PlanPrice } from '../../types';

export function usePlan(id: string) {
  return useQuery({ queryKey: ['plan', id], queryFn: () => api<Plan>(`/plans/${id}/`) });
}

export function useCreatePlan() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: {
      name: string;
      download_kbps: number;
      upload_kbps: number;
      billing_type: Plan['billing_type'];
      validity_days: number;
    }) => api<Plan>('/plans/', { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['plans'] }),
  });
}

export function useAddPlanPrice(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Omit<PlanPrice, 'effective_to'>) =>
      api<PlanPrice>(`/plans/${id}/prices/`, { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['plan', id] }),
  });
}
