import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Connection } from '../../types';

export function useConnection(id: string) {
  return useQuery({ queryKey: ['connection', id], queryFn: () => api<Connection>(`/connections/${id}/`) });
}

export type Action = 'activate' | 'suspend' | 'disconnect' | 'terminate';

export function useConnectionAction(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ action, reason }: { action: Action; reason: string }) =>
      api<Connection>(`/connections/${id}/${action}/`, { method: 'POST', body: { reason } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['connection', id] }),
  });
}
