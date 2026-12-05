import { useMutation, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Ticket, TicketPriority } from '../../types';

interface Input {
  customer: string;
  category: number;
  priority: TicketPriority;
  body: string;
}

export function useCreateTicket() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Input) => api<Ticket>('/crm/tickets/', { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['tickets'] }),
  });
}
