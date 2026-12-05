/** CRM types (tickets, leads). Keep in sync with backend/apps/crm/serializers.py. */
import type { TicketPriority, TicketStatus } from './index';

export interface TicketEvent {
  id: number;
  event_type: 'comment' | 'status' | 'assign' | 'call';
  body: string;
  actor: string | null;
  created_at: string;
}

export interface Ticket {
  id: string;
  ticket_no: string;
  /** null only for an auto-created outage master ticket (see `incident`) */
  customer: string | null;
  connection: string | null;
  category: number;
  priority: TicketPriority;
  status: TicketStatus;
  assigned_to: string | null;
  sla_due_at: string | null;
  opened_at: string;
  closed_at: string | null;
  incident: number | null;
  events: TicketEvent[];
}

export interface TicketCategory {
  id: number;
  name: string;
}

export type LeadStatus = 'new' | 'surveyed' | 'converted' | 'rejected';

export interface Lead {
  id: number;
  name: string;
  phone: string;
  zone: number | null;
  source: string;
  status: LeadStatus;
  assigned_to: string | null;
  converted_customer: string | null;
}

export type WorkOrderKind = 'survey' | 'install' | 'repair';
export type WorkOrderStatus = 'pending' | 'scheduled' | 'in_progress' | 'done' | 'cancelled';

/** Field service job (backend apps/crm/work_orders.py). Carries all on-site info. */
export interface WorkOrder {
  id: string;
  wo_no: string;
  kind: WorkOrderKind;
  status: WorkOrderStatus;
  ticket: string | null;
  ticket_no: string | null;
  lead: number | null;
  lead_name: string | null;
  lead_phone: string | null;
  customer: string | null;
  customer_name: string | null;
  customer_code: string | null;
  customer_phone: string | null;
  connection: string | null;
  pppoe_username: string | null;
  onu_serial: string | null;
  technician: string | null;
  scheduled_at: string | null;
  address: string;
  description: string;
  result: string;
  cancel_reason: string;
  created_by: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface Technician {
  username: string;
  first_name: string;
  last_name: string;
}

export interface CallLog {
  id: string;
  customer: string;
  customer_name: string;
  customer_phone: string;
  direction: 'inbound' | 'outbound';
  summary: string;
  follow_up_at: string | null;
  follow_up_done_at: string | null;
  created_by: string;
  created_at: string;
}

export interface TimelineItem {
  at: string;
  kind: 'invoice' | 'payment' | 'adjustment' | 'ticket_open' | 'ticket_close' | 'work_order' | 'status' | 'call' | 'message';
  title: string;
  detail: string;
  amount: string | null;
  link: string;
}
