export interface RadiusSession {
  id: number;
  connection: string;
  pppoe_username: string;
  acct_session_id: string;
  nas_ip: string;
  framed_ip: string | null;
  mac: string;
  started_at: string | null;
  stopped_at: string | null;
  bytes_in: number;
  bytes_out: number;
  terminate_cause: string;
  mac_mismatch: boolean;
}

export interface Alert {
  id: number;
  device: string;
  device_name: string;
  device_ip: string;
  onu: string | null;
  onu_serial: string | null;
  kind: 'device_down' | 'onu_low_signal' | 'pon_outage';
  severity: 'warning' | 'critical';
  message: string;
  opened_at: string;
  resolved_at: string | null;
  ack_by: string | null;
  ack_at: string | null;
}

export interface Incident {
  id: number;
  device: string;
  device_name: string;
  port_no: number;
  started_at: string;
  ended_at: string | null;
  affected_count: number;
  baseline_online: number;
  ticket: string | null;
  ticket_no: string | null;
  connections: { connection: string; pppoe_username: string | null; customer_name: string }[];
}

export interface DowntimeReport {
  start: string;
  end: string;
  period_minutes: number;
  summary: {
    incidents: number;
    ongoing: number;
    outage_minutes: number;
    affected_connections: number;
    connection_downtime_minutes: number;
    offline_connections: number;
    offline_minutes: number;
  };
  ports: {
    device: string;
    device_name: string;
    port_no: number;
    incidents: number;
    affected_onus: number;
    downtime_minutes: number;
    availability_pct: number;
  }[];
  connections: {
    connection: string;
    pppoe_username: string | null;
    customer_name: string;
    incidents: number;
    downtime_minutes: number;
    availability_pct: number;
  }[];
  offline: OfflineRow[];
  tickets: { total: number; met: number; breached: number; pending: number; no_sla: number; met_pct: number | null };
}

/** Per-connection offline time from live-status transitions (any cause). */
export interface OfflineRow {
  connection: string;
  pppoe_username: string | null;
  customer_name: string;
  drops: number;
  downtime_minutes: number;
  availability_pct: number;
}

export interface StatusLogEntry {
  id: number;
  status: 'online' | 'offline' | 'unknown';
  changed_at: string;
}

export interface UsagePoint {
  bytes_in: number; // customer upload
  bytes_out: number; // customer download
}

export interface ConnectionUsage extends UsagePoint {
  month: string;
  daily: (UsagePoint & { day: string })[];
  monthly: (UsagePoint & { month: string })[];
}

export interface TopUser extends UsagePoint {
  connection: string;
  pppoe_username: string | null;
  customer_name: string;
  plan_name: string;
  total: number;
}
