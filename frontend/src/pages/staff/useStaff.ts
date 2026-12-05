import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Paginated, Role, Staff } from '../../types';

export function useRoles() {
  return useQuery({
    queryKey: ['roles-all'],
    queryFn: () => api<Paginated<{ id: number; name: Role }>>('/accounts/roles/?page=1'),
    select: (data) => data.results,
  });
}

export function useCreateStaff() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: { username: string; password: string; email: string; roles: Role[] }) =>
      api<Staff>('/accounts/staff/', { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['staff'] }),
  });
}

export function useUpdateStaff(id: number) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<Pick<Staff, 'is_active' | 'roles'>>) =>
      api<Staff>(`/accounts/staff/${id}/`, { method: 'PATCH', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['staff'] }),
  });
}
