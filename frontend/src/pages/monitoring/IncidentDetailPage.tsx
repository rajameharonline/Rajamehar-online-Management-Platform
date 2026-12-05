import { useQuery } from '@tanstack/react-query';
import { Link, useParams } from 'react-router-dom';

import { api } from '../../api/client';
import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import { DateText } from '../../components/ui/format';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import type { Incident } from '../../types';

export default function IncidentDetailPage() {
  const { id = '' } = useParams();
  const { data: inc, isLoading, error } = useQuery({
    queryKey: ['incident', id],
    queryFn: () => api<Incident>(`/monitoring/incidents/${id}/`),
  });

  if (isLoading) return <Skeleton rows={5} />;
  if (error || !inc) return <ErrorState message="আউটেজ পাওয়া যায়নি" />;

  return (
    <div>
      <PageHeader title={`${inc.device_name} · PON${inc.port_no}`} breadcrumbs={['আউটেজ']} />
      <div className="mb-4 flex flex-wrap gap-6 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <div>
          <div className="text-xs text-navy/50">অবস্থা</div>
          <StatusBadge status={inc.ended_at ? 'ended' : 'ongoing'} />
        </div>
        <div>
          <div className="text-xs text-navy/50">প্রভাবিত ONU</div>
          <div className="font-medium tabular-nums">
            {inc.affected_count} / {inc.baseline_online}
          </div>
        </div>
        <div>
          <div className="text-xs text-navy/50">শুরু</div>
          <DateText value={inc.started_at} />
        </div>
        <div>
          <div className="text-xs text-navy/50">শেষ</div>
          <DateText value={inc.ended_at} />
        </div>
        <div>
          <div className="text-xs text-navy/50">টিকেট</div>
          {inc.ticket ? (
            <Link to={`/tickets/${inc.ticket}`} className="font-medium text-primary hover:underline">
              {inc.ticket_no}
            </Link>
          ) : (
            '—'
          )}
        </div>
        <div>
          <div className="text-xs text-navy/50">OLT</div>
          <Link to={`/network/devices/${inc.device}`} className="font-medium text-primary hover:underline">
            {inc.device_name}
          </Link>
        </div>
      </div>
      <h2 className="mb-2 text-sm font-semibold text-navy">প্রভাবিত সংযোগ ({inc.connections.length})</h2>
      <DataTable
        columns={[
          {
            key: 'pppoe_username',
            label: 'সংযোগ',
            priority: 1,
            cell: (r) => (
              <Link to={`/connections/${r.connection}`} className="text-primary hover:underline">
                {r.pppoe_username ?? r.connection}
              </Link>
            ),
          },
          { key: 'customer_name', label: 'গ্রাহক', priority: 1 },
        ]}
        rows={inc.connections}
        isLoading={false}
        error={null}
        rowKey={(r) => r.connection}
        emptyMessage="ONU-গুলো কোনো সংযোগের সাথে যুক্ত নয়"
      />
    </div>
  );
}
