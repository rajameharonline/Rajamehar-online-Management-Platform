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
