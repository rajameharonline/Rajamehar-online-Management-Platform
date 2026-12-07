import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../../api/client';

export interface PlanQuote {
  plan: number;
  plan_name: string;
  days_remaining: number;
  days_in_month: number;
  net: string;
  vat: string;
  total: string;
  billed_this_month: boolean;
}

export interface PlanChange {
  id: number;
  from_plan: string;
  to_plan: string;
  changed_at: string;
  days_remaining: number;
  days_in_month: number;
  prorata_amount: string;
  invoice: string | null;
  invoice_no: string | null;
  adjustment_pending: boolean | null;
  reason: string;
  changed_by: string | null;
}

export function usePlanQuote(connectionId: string, planId: number | null) {
  return useQuery({
    queryKey: ['plan-quote', connectionId, planId],
    queryFn: () => api<PlanQuote>(`/connections/${connectionId}/plan-quote/?plan=${planId}`),
    enabled: planId !== null,
    retry: false,
  });
}

export function usePlanChanges(connectionId: string) {
  return useQuery({
    queryKey: ['plan-changes', connectionId],
    queryFn: () => api<PlanChange[]>(`/connections/${connectionId}/plan-changes/`),
  });
}

export function useChangePlan(connectionId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { plan: number; reason: string }) =>
      api<PlanChange>(`/connections/${connectionId}/change-plan/`, { method: 'POST', body }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['connection', connectionId] });
      qc.invalidateQueries({ queryKey: ['plan-changes', connectionId] });
    },
  });
}
