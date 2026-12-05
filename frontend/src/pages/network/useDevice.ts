import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { CredentialRef, Device, Paginated } from '../../types';

export function useDevice(id: string) {
  return useQuery({ queryKey: ['device', id], queryFn: () => api<Device>(`/network/devices/${id}/`) });
}

export function useCredentials() {
  return useQuery({
    queryKey: ['credentials-all'],
    queryFn: () => api<Paginated<CredentialRef>>('/network/credentials/?page=1'),
    select: (data) => data.results,
  });
}

interface DeviceInput {
  type: Device['type'];
  name: string;
  mgmt_ip: string;
  vendor?: string;
  model?: string;
  credential?: number | null;
  radius_credential?: number | null;
}

export function useCreateDevice() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: DeviceInput) => api<Device>('/network/devices/', { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['devices'] }),
  });
}

export function useCreateCredential() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { vault_key: string; kind: CredentialRef['kind'] }) =>
      api<CredentialRef>('/network/credentials/', { method: 'POST', body: data }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['credentials'] });
      qc.invalidateQueries({ queryKey: ['credentials-all'] });
    },
  });
}
