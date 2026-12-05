import { useQuery } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Invoice } from '../../types';

export function useInvoice(id: string) {
  return useQuery({ queryKey: ['invoice', id], queryFn: () => api<Invoice>(`/billing/invoices/${id}/`) });
}
