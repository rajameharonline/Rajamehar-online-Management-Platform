import { useQuery } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Payment } from '../../types';

export function usePayment(id: string) {
  return useQuery({ queryKey: ['payment', id], queryFn: () => api<Payment>(`/payments/${id}/`) });
}
