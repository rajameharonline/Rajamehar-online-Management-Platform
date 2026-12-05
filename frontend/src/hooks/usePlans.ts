import { useQuery } from '@tanstack/react-query';

import { api } from '../api/client';
import type { Paginated, Plan } from '../types';

/** First page only (plans are few and admin-managed) — good enough for a dropdown. */
export function usePlans() {
  return useQuery({
    queryKey: ['plans-all'],
    queryFn: () => api<Paginated<Plan>>('/plans/?page=1'),
    select: (data) => data.results.filter((p) => p.is_active),
  });
}
