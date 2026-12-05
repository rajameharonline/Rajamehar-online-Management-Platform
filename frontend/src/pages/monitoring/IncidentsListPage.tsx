import { useState } from 'react';
import { Link } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import { DateText } from '../../components/ui/format';
import StatusBadge from '../../components/ui/StatusBadge';
import Tabs from '../../components/ui/Tabs';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Incident } from '../../types';

const OPEN = { open: 'true' };
const ALL = {};

/** PON outages detected by the OLT poller; each has one auto master ticket. */
export default function IncidentsListPage() {
  const [tab, setTab] = useState('open');
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<Incident>(
    'incidents',
    '/monitoring/incidents/',
    tab === 'open' ? OPEN : ALL,
  );

  return (
    <div>
      <PageHeader title="আউটেজ" />
      <Tabs
        items={[
          { value: 'open', label: 'চলমান' },
          { value: 'all', label: 'সব' },
        ]}
        value={tab}
        onChange={(v) => {
          setTab(v);
          setPage(1);
        }}
      />
      <DataTable
        columns={[
          {
            key: 'where',
            label: 'OLT / পোর্ট',
            priority: 1,
            cell: (r) => (
              <Link to={`/monitoring/incidents/${r.id}`} className="text-primary hover:underline">
                {r.device_name} · PON{r.port_no}
              </Link>
            ),
          },
          { key: 'state', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.ended_at ? 'ended' : 'ongoing'} /> },
          {
            key: 'affected',
            label: 'প্রভাবিত ONU',
            align: 'right',
            priority: 1,
            cell: (r) => `${r.affected_count} / ${r.baseline_online}`,
          },
          { key: 'started_at', label: 'শুরু', priority: 2, cell: (r) => <DateText value={r.started_at} /> },
          {
            key: 'ticket_no',
            label: 'টিকেট',
            priority: 2,
            cell: (r) =>
              r.ticket ? (
                <Link to={`/tickets/${r.ticket}`} className="text-primary hover:underline">
                  {r.ticket_no}
                </Link>
              ) : (
                '—'
              ),
          },
          { key: 'ended_at', label: 'শেষ', priority: 3, cell: (r) => <DateText value={r.ended_at} /> },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage={tab === 'open' ? 'কোনো চলমান আউটেজ নেই' : 'কোনো আউটেজ নেই'}
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
