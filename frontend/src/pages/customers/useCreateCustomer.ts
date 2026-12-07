import { useMutation, useQueryClient } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Customer } from '../../types';

interface Input {
  customer_code: string;
  name: string;
  phone: string;
  email: string;
  address: string;
  zone?: number | null;
  latitude?: string | null;
  longitude?: string | null;
}

export function useCreateCustomer() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Input) => api<Customer>('/customers/', { method: 'POST', body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['customers'] }),
  });
}
