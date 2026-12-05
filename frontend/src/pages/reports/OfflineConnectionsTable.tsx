import { Link } from 'react-router-dom';

import DataTable from '../../components/table/DataTable';
import type { OfflineRow } from '../../types';
import { formatMinutes } from './useDowntimeReport';

/** Offline time per connection from live-status history: single-customer faults included. */
export default function OfflineConnectionsTable({ rows }: { rows: OfflineRow[] }) {
  return (
    <>
      <h2 className="mb-1 mt-6 text-sm font-semibold text-navy">সংযোগ অফলাইন সময় (সব কারণ)</h2>
      <p className="mb-2 text-xs text-text-muted">
        লাইভ স্ট্যাটাস ইতিহাস থেকে — একক গ্রাহকের সমস্যা ও PON আউটেজ দুটোই; অজানা সময় গণনা হয় না।
      </p>
      <DataTable
        columns={[
          {
            key: 'pppoe_username',
            label: 'সংযোগ',
            priority: 1,
            cell: (c) => (
              <Link to={`/connections/${c.connection}`} className="text-primary hover:underline">
                {c.pppoe_username ?? c.connection}
              </Link>
            ),
          },
          { key: 'customer_name', label: 'গ্রাহক', priority: 2 },
          { key: 'downtime_minutes', label: 'অফলাইন', align: 'right', priority: 1, cell: (c) => formatMinutes(c.downtime_minutes) },
          { key: 'availability_pct', label: 'প্রাপ্যতা', align: 'right', priority: 2, cell: (c) => `${c.availability_pct.toFixed(3)}%` },
          { key: 'drops', label: 'বিচ্ছিন্ন হয়েছে', align: 'right', priority: 3, cell: (c) => c.drops.toLocaleString('bn-BD') },
        ]}
        rows={rows}
        isLoading={false}
        error={null}
        rowKey={(c) => c.connection}
        emptyMessage="এই সময়ে কোনো সংযোগ অফলাইন ছিল না"
      />
    </>
  );
}
