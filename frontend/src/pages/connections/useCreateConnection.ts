import { useMutation, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Connection } from '../../types';

interface Input {
  customer: string;
  plan: number;
  type: Connection['type'];
  pppoe_username: string;
  pppoe_password?: string;
  billing_day: number;
}

export function useCreateConnection() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Input) => api<Connection>('/connections/', { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['connections'] }),
  });
}
