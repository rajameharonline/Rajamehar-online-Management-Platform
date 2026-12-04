import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Connection } from '../../types';

export function useConnection(id: string) {
  return useQuery({ queryKey: ['connection', id], queryFn: () => api<Connection>(`/connections/${id}/`) });
}

type Action = 'activate' | 'suspend' | 'disconnect';

export function useConnectionAction(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ action, reason }: { action: Action; reason: string }) =>
      api<Connection>(`/connections/${id}/${action}/`, { method: 'POST', body: { reason } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['connection', id] }),
  });
}
