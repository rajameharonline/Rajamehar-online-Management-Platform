import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import { useAuth } from '../../hooks/useAuth';
import type { Technician, WorkOrder, WorkOrderKind } from '../../types/crm';

export const KIND_LABEL: Record<WorkOrderKind, string> = {
  survey: 'সার্ভে',
  install: 'ইনস্টলেশন',
  repair: 'মেরামত',
};

const OFFICE = ['admin', 'support', 'noc'] as const;

/** True for a technician without an office role (sees only their own work orders). */
export function useIsFieldOnly(): boolean {
  const { me } = useAuth();
  if (!me || me.is_superuser) return false;
  return me.roles.includes('technician') && !me.roles.some((r) => (OFFICE as readonly string[]).includes(r));
}

export function useWorkOrder(id: string) {
  return useQuery({ queryKey: ['work-order', id], queryFn: () => api<WorkOrder>(`/crm/work-orders/${id}/`) });
}

export function useTechnicians(enabled = true) {
  return useQuery({
    queryKey: ['technicians'],
    queryFn: () => api<Technician[]>('/crm/work-orders/technicians/'),
    enabled,
  });
}

export interface NewWorkOrder {
  kind: WorkOrderKind;
  ticket?: string;
  lead?: number;
  customer?: string;
  connection?: string;
  address: string;
  description: string;
}

export function useCreateWorkOrder() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: NewWorkOrder) => api<WorkOrder>('/crm/work-orders/', { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['work-orders'] }),
  });
}

type ActionBody =
  | { action: 'assign'; technician: string; scheduled_at: string }
  | { action: 'start' }
  | { action: 'complete'; result: string; onu_serial: string }
  | { action: 'cancel'; reason: string };

export function useWorkOrderAction(id: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ action, ...body }: ActionBody) =>
      api<WorkOrder>(`/crm/work-orders/${id}/${action}/`, { method: 'POST', body }),
    onSuccess: (wo) => {
      qc.setQueryData(['work-order', id], wo);
      qc.invalidateQueries({ queryKey: ['work-orders'] });
    },
  });
}
