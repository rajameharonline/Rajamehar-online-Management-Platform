import { useQuery } from '@tanstack/react-query';

import { api } from '../../api/client';

export interface Company {
  name: string;
  address: string;
  phone: string;
  email: string;
  bin: string;
}

/** Issuer details printed on invoices/receipts (backend settings.COMPANY). */
export function useCompany() {
  return useQuery({ queryKey: ['company'], queryFn: () => api<Company>('/core/company/'), staleTime: Infinity });
}
