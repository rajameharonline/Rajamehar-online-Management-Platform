import { useQuery } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Customer } from '../../types';

export function useCustomer(id: string) {
  return useQuery({ queryKey: ['customer', id], queryFn: () => api<Customer>(`/customers/${id}/`) });
}
