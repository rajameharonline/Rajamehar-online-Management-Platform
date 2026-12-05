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
  kind: 'device_down' | 'onu_low_signal';
  severity: 'warning' | 'critical';
  message: string;
  opened_at: string;
  resolved_at: string | null;
  ack_by: string | null;
  ack_at: string | null;
}
