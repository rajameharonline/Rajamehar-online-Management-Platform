import { useQuery } from '@tanstack/react-query';

import { api } from '../../../api/client';

export interface CtxDevice {
  name: string;
  type: string;
  status: string;
  last_checked_at: string | null;
}

export interface CtxConnection {
  id: string;
  pppoe_username: string | null;
  type: string;
  status: string;
  plan: string;
  online_status: string;
  last_online_at: string | null;
  sync_status: string;
  sync_error: string;
  nas: CtxDevice | null;
  session: {
    framed_ip: string | null;
    mac: string;
    started_at: string | null;
    stopped_at: string | null;
    mac_mismatch: boolean;
  } | null;
  onus: { id: string; serial: string; status: string; rx_power_dbm: string | null; olt: CtxDevice | null; port_no: number | null }[];
  alerts: { kind: string; severity: string; message: string }[];
  outage: { id: number; started_at: string } | null;
}

export interface TicketContext {
  customer: { id: string; name: string; customer_code: string; phone: string; address: string } | null;
  connections: CtxConnection[];
  dues: { balance: string; open_invoices: number; oldest_due_date: string | null } | null;
}

export function useTicketContext(ticketId: string) {
  return useQuery({
    queryKey: ['ticket-context', ticketId],
    queryFn: () => api<TicketContext>(`/crm/tickets/${ticketId}/context/`),
    refetchInterval: 60_000, // live status
  });
}
