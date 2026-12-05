import { useQuery } from '@tanstack/react-query';

import { api } from '../api/client';
import type { Paginated, TicketCategory } from '../types';

export function useTicketCategories() {
  return useQuery({
    queryKey: ['ticket-categories'],
    queryFn: () => api<Paginated<TicketCategory>>('/crm/categories/?page=1'),
    select: (data) => data.results,
  });
}
