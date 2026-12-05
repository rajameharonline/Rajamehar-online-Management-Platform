import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../../api/client';
import type { OltPort, Onu, OnuSignalLog } from '../../../types';

export function useOnu(id: string) {
  return useQuery({ queryKey: ['onu', id], queryFn: () => api<Onu>(`/network/onus/${id}/`) });
}

export function useOnuSignal(id: string) {
  return useQuery({
    queryKey: ['onu-signal', id],
    queryFn: () => api<OnuSignalLog[]>(`/network/onus/${id}/signal/`),
  });
}

export function useBindOnu(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (connection: string | null) =>
      api<Onu>(`/network/onus/${id}/`, { method: 'PATCH', body: { connection } }),
    onSuccess: (onu) => {
      qc.setQueryData(['onu', id], onu);
      qc.invalidateQueries({ queryKey: ['onus'] });
    },
  });
}

export function useOltPorts(deviceId: string, enabled: boolean) {
  return useQuery({
    queryKey: ['olt-ports', deviceId],
    queryFn: () => api<OltPort[]>(`/network/olt-ports/?device=${deviceId}`),
    enabled,
  });
}

export function usePollOlt(deviceId: string) {
  return useMutation({
    mutationFn: () => api<void>(`/network/devices/${deviceId}/poll/`, { method: 'POST' }),
  });
}
