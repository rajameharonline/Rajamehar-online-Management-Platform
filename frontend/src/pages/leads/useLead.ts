import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Customer, Lead } from '../../types';

export function useLead(id: string) {
  return useQuery({ queryKey: ['lead', id], queryFn: () => api<Lead>(`/crm/leads/${id}/`) });
}

export function useCreateLead() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { name: string; phone: string; source: string }) =>
      api<Lead>('/crm/leads/', { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['leads'] }),
  });
}

export function useConvertLead(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (customer: Customer) =>
      api<Lead>(`/crm/leads/${id}/convert/`, { method: 'POST', body: { customer: customer.id } }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['lead', id] });
      qc.invalidateQueries({ queryKey: ['leads'] });
    },
  });
}
