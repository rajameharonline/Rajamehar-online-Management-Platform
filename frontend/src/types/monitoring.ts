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
