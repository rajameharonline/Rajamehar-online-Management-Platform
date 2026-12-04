import { useQuery } from '@tanstack/react-query';

import { api } from '../../api/client';
import type { Paginated } from '../../types';

/** Counts only (no dedicated stats endpoint yet) — cheap enough for a small admin dashboard. */
export function useDashboardStats() {
  return useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: async () => {
      const [customers, overdue, openTickets, failedSync] = await Promise.all([
        api<Paginated<unknown>>('/customers/?status=active&page=1'),
        api<Paginated<unknown>>('/billing/invoices/?status=issued&page=1'),
        api<Paginated<unknown>>('/crm/tickets/?status=open&page=1'),
        api<Paginated<unknown>>('/connections/?status=active&page=1'),
      ]);
      return {
        activeCustomers: customers.count,
        openInvoices: overdue.count,
        openTickets: openTickets.count,
        activeConnections: failedSync.count,
      };
    },
  });
}
