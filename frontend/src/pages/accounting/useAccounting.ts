import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { CashClosing, CashSummary, DuesReport, Expense, ExpenseCategory, PaidVia, PnlReport } from '../../types/accounting';

export const PAID_VIA_LABEL: Record<PaidVia, string> = { cash: 'নগদ', bank: 'ব্যাংক', bkash: 'bKash' };
export const todayIso = () => new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Dhaka' });

export function useExpenseCategories() {
  return useQuery({
    queryKey: ['expense-categories'],
    queryFn: () => api<ExpenseCategory[]>('/accounting/expense-categories/'),
  });
}

export interface NewExpense {
  category: number;
  amount: string;
  spent_on: string;
  paid_via: PaidVia;
  vendor: string;
  note: string;
}

export function useCreateExpense() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ key, ...body }: NewExpense & { key: string }) =>
      api<Expense>('/accounting/expenses/', { method: 'POST', body, idempotencyKey: key }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['expenses'] });
      qc.invalidateQueries({ queryKey: ['cash-today'] });
    },
  });
}

export function useVoidExpense() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason: string }) =>
      api<Expense>(`/accounting/expenses/${id}/void/`, { method: 'POST', body: { reason } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['expenses'] }),
  });
}

export function useCashToday(date: string) {
  return useQuery({
    queryKey: ['cash-today', date],
    queryFn: () => api<CashSummary>(`/accounting/cash-closings/today/?date=${date}`),
    enabled: !!date,
  });
}

export function useCloseCash() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: { business_date: string; counted_cash: string; note: string }) =>
      api<CashClosing>('/accounting/cash-closings/', { method: 'POST', body }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['cash-today'] });
      qc.invalidateQueries({ queryKey: ['cash-closings'] });
    },
  });
}

export function usePnl(start: string, end: string) {
  return useQuery({
    queryKey: ['pnl', start, end],
    queryFn: () => api<PnlReport>(`/accounting/reports/pnl/?start=${start}&end=${end}`),
    enabled: !!start && !!end && start <= end,
  });
}

export function useDues() {
  return useQuery({ queryKey: ['dues'], queryFn: () => api<DuesReport>('/accounting/reports/dues/') });
}
