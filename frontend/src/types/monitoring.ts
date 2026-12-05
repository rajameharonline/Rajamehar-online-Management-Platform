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
