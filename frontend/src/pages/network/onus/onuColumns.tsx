import { Link } from 'react-router-dom';

import type { Column } from '../../../components/table/types';
import { DateText, DbmText } from '../../../components/ui/format';
import StatusBadge from '../../../components/ui/StatusBadge';
import type { Onu } from '../../../types';

export const onuColumns: Column<Onu>[] = [
  {
    key: 'serial',
    label: 'সিরিয়াল',
    priority: 1,
    cell: (r) => (
      <Link to={`/network/onus/${r.id}`} className="font-mono text-primary hover:underline">
        {r.serial}
      </Link>
    ),
  },
  { key: 'status', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.status} /> },
  {
    key: 'rx_power_dbm',
    label: 'Rx',
    align: 'right',
    priority: 1,
    cell: (r) =>
      r.signal === 'low' ? (
        <span className="inline-flex items-center gap-2">
          <DbmText value={r.rx_power_dbm} />
          <StatusBadge status="signal_low" />
        </span>
      ) : (
        <DbmText value={r.rx_power_dbm} />
      ),
  },
  {
    key: 'port',
    label: 'OLT / পোর্ট',
    priority: 2,
    cell: (r) => (r.device_name ? `${r.device_name} · PON${r.port_no} · ${r.onu_index}` : '—'),
  },
  {
    key: 'connection_username',
    label: 'সংযোগ',
    priority: 2,
    cell: (r) =>
      r.connection ? (
        <Link to={`/connections/${r.connection}`} className="text-primary hover:underline">
          {r.connection_username}
        </Link>
      ) : (
        '—'
      ),
  },
  { key: 'tx_power_dbm', label: 'Tx', align: 'right', priority: 3, cell: (r) => <DbmText value={r.tx_power_dbm} /> },
  { key: 'last_polled_at', label: 'শেষ পোল', priority: 3, cell: (r) => <DateText value={r.last_polled_at} /> },
];
