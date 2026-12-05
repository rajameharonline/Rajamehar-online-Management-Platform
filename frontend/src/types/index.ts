/** Shared API types. Keep in sync with backend serializers (backend/apps, serializers.py files). */
export type Role = 'admin' | 'billing' | 'support' | 'noc';

export interface Me {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  email: string;
  is_superuser: boolean;
  roles: Role[];
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export type ConnectionStatus = 'pending' | 'active' | 'suspended' | 'disconnected';
export type InvoiceStatus = 'draft' | 'issued' | 'partial' | 'paid' | 'void';
export type TicketStatus = 'open' | 'in_progress' | 'escalated' | 'resolved' | 'closed';
export type TicketPriority = 'low' | 'medium' | 'high' | 'critical';

export interface Plan {
  id: number;
  name: string;
  download_kbps: number;
  upload_kbps: number;
  billing_type: 'prepaid' | 'postpaid';
  is_active: boolean;
}

export interface Customer {
  id: string;
  customer_code: string;
  name: string;
  phone: string;
  email: string;
  address: string;
  zone: number | null;
  reseller: number | null;
  status: 'active' | 'suspended' | 'disconnected';
  joined_at: string | null;
}

export interface ConnectionMac {
  mac: string;
  is_active: boolean;
  first_seen: string;
  last_seen: string | null;
}

export interface Connection {
  id: string;
  customer: string;
  plan: number;
  type: 'pppoe' | 'hotspot' | 'static' | 'onu';
  pppoe_username: string | null;
  static_ip: string | null;
  nas: number | null;
  status: ConnectionStatus;
  activated_at: string | null;
  billing_day: number;
  sync_status: 'pending' | 'synced' | 'failed';
  sync_error: string;
  synced_at: string | null;
  macs: ConnectionMac[];
}

export interface InvoiceLine {
  description: string;
  qty: number;
  unit_price: string;
  amount: string;
}

export interface Invoice {
  id: string;
  invoice_no: string;
  customer: string;
  connection?: string;
  period_month: string;
  subtotal: string;
  vat: string;
  discount: string;
  total: string;
  paid_amount: string;
  due_date: string;
  status: InvoiceStatus;
  lines?: InvoiceLine[];
}

export interface Allocation {
  invoice: string;
  invoice_no: string;
  amount: string;
}

export interface Payment {
  id: string;
  customer?: string;
  method: 'cash' | 'bkash' | 'nagad' | 'bank' | 'wallet';
  amount: string;
  status: 'pending' | 'success' | 'failed' | 'refunded';
  paid_at: string | null;
  note?: string;
  received_by?: string | null;
  allocations?: Allocation[];
}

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
  customer: string;
  connection: string | null;
  category: number;
  priority: TicketPriority;
  status: TicketStatus;
  assigned_to: string | null;
  sla_due_at: string | null;
  opened_at: string;
  closed_at: string | null;
  events: TicketEvent[];
}
