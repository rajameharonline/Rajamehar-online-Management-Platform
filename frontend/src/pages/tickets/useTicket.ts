import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Ticket } from '../../types';

export function useTicket(id: string) {
  return useQuery({ queryKey: ['ticket', id], queryFn: () => api<Ticket>(`/crm/tickets/${id}/`) });
}

export function useAddComment(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: string) => api<Ticket>(`/crm/tickets/${id}/comment/`, { method: 'POST', body: { body } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['ticket', id] }),
  });
}

export function useChangeStatus(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (status: Ticket['status']) =>
      api<Ticket>(`/crm/tickets/${id}/status/`, { method: 'POST', body: { status } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['ticket', id] }),
  });
}
