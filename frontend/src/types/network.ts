export interface Onu {
  id: string;
  serial: string;
  mac: string;
  model: string;
  status: 'unknown' | 'online' | 'offline';
  signal: 'ok' | 'low' | 'unknown';
  rx_power_dbm: string | null;
  tx_power_dbm: string | null;
  device: string | null;
  device_name: string | null;
  port_no: number | null;
  onu_index: number | null;
  connection: string | null;
  connection_username: string | null;
  registered_at: string | null;
  last_polled_at: string | null;
}

export interface OltPort {
  id: number;
  port_no: number;
  port_type: 'pon' | 'uplink';
  max_onu: number;
  online: number;
  total: number;
}

export interface OnuSignalLog {
  sampled_at: string;
  rx_power_dbm: string | null;
  tx_power_dbm: string | null;
  status: string;
}
