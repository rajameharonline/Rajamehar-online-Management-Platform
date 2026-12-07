/** Admin-only types: network devices/credentials, staff/roles. Keep in sync with
 * backend/apps/network and backend/apps/accounts serializers. */
import type { Role } from './index';

export interface CredentialRef {
  id: number;
  vault_key: string;
  kind: 'api' | 'ssh' | 'snmp' | 'radius';
  updated_at: string;
}

export interface Device {
  id: string;
  type: 'mikrotik' | 'olt' | 'router' | 'switch';
  vendor: string;
  model: string;
  name: string;
  mgmt_ip: string;
  api_port: number;
  firmware: string;
  zone: number | null;
  credential: number | null;
  radius_credential: number | null;
  is_active: boolean;
  last_seen: string | null;
  polling_method: '' | 'snmp' | 'cli' | 'api';
  health_status: 'unknown' | 'up' | 'down';
  health_latency_ms: number | null;
  health_checked_at: string | null;
}

export interface Staff {
  id: number;
  username: string;
  first_name: string;
  last_name: string;
  email: string;
  is_active: boolean;
  roles: Role[];
  password?: string;
  last_login: string | null;
  date_joined: string;
}

export type ZoneType = 'branch' | 'pop' | 'area';

export interface ZoneStats {
  customers: number;
  active_connections: number;
  devices: number;
  dues: string;
}

export interface Zone {
  id: number;
  name: string;
  type: ZoneType;
  parent: number | null;
  stats: ZoneStats | null;
  created_at: string;
}

export interface NotificationMessage {
  id: number;
  channel: 'email' | 'sms';
  template_code: string;
  to_addr: string;
  subject: string;
  status: 'queued' | 'sent' | 'failed';
  attempts: number;
  error: string;
  sent_at: string | null;
  created_at: string;
  customer: string | null;
  customer_name: string | null;
  customer_code: string | null;
}
