import { Link } from 'react-router-dom';

import type { Column } from '../../components/table/types';
import { BytesText, DateText, MacText } from '../../components/ui/format';
import StatusBadge from '../../components/ui/StatusBadge';
import type { RadiusSession } from '../../types';

const userColumn: Column<RadiusSession> = {
  key: 'pppoe_username',
  label: 'ইউজার',
  priority: 1,
  cell: (r) => (
    <Link to={`/connections/${r.connection}`} className="text-primary hover:underline">
      {r.pppoe_username}
    </Link>
  ),
};

const baseColumns: Column<RadiusSession>[] = [
  { key: 'mac', label: 'MAC', priority: 1, cell: (r) => (r.mac ? <MacText value={r.mac} /> : '—') },
  {
    key: 'mac_mismatch',
    label: 'MAC যাচাই',
    priority: 1,
    cell: (r) => <StatusBadge status={r.mac_mismatch ? 'mac_mismatch' : 'mac_ok'} />,
  },
  { key: 'state', label: 'অবস্থা', priority: 2, cell: (r) => <StatusBadge status={r.stopped_at ? 'offline' : 'online'} /> },
  { key: 'started_at', label: 'শুরু', priority: 2, cell: (r) => <DateText value={r.started_at} /> },
  { key: 'framed_ip', label: 'IP', priority: 3, cell: (r) => <span className="font-mono text-xs">{r.framed_ip ?? '—'}</span> },
  { key: 'nas_ip', label: 'NAS', priority: 3, cell: (r) => <span className="font-mono text-xs">{r.nas_ip}</span> },
  {
    key: 'bytes',
    label: 'ডেটা',
    align: 'right',
    priority: 3,
    cell: (r) => <BytesText value={r.bytes_in + r.bytes_out} />,
  },
];

/** With the user column for cross-connection lists; without it on a connection's own page. */
export const sessionColumns = (withUser: boolean) => (withUser ? [userColumn, ...baseColumns] : baseColumns);
