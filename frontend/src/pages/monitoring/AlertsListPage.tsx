import { useState } from 'react';
import { Link } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import Button from '../../components/ui/Button';
import { DateText } from '../../components/ui/format';
import PermissionGate from '../../components/ui/PermissionGate';
import StatusBadge from '../../components/ui/StatusBadge';
import Tabs from '../../components/ui/Tabs';
import { useToast } from '../../components/ui/Toast';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Alert } from '../../types';
import { useAcknowledgeAlert } from './useAlerts';

const OPEN = { open: 'true' };
const ALL = {};

/** Opened/resolved automatically by the device health checker; staff only acknowledge. */
export default function AlertsListPage() {
  const [tab, setTab] = useState('open');
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<Alert>(
    'alerts',
    '/monitoring/alerts/',
    tab === 'open' ? OPEN : ALL,
  );
  const ack = useAcknowledgeAlert();
  const toast = useToast();

  return (
    <div>
      <PageHeader title="অ্যালার্ট" />
      <Tabs
        items={[
          { value: 'open', label: 'খোলা' },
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
            key: 'device_name',
            label: 'ডিভাইস',
            priority: 1,
            cell: (r) => (
              <span>
                <Link to={`/network/devices/${r.device}`} className="text-primary hover:underline">
                  {r.device_name}
                </Link>
                {r.onu && (
                  <Link to={`/network/onus/${r.onu}`} className="ml-2 font-mono text-xs text-primary hover:underline">
                    {r.onu_serial}
                  </Link>
                )}
              </span>
            ),
          },
          { key: 'severity', label: 'মাত্রা', priority: 1, cell: (r) => <StatusBadge status={r.severity} /> },
          { key: 'state', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.resolved_at ? 'resolved' : 'open'} /> },
          { key: 'opened_at', label: 'শুরু', priority: 2, cell: (r) => <DateText value={r.opened_at} /> },
          { key: 'message', label: 'বিবরণ', priority: 3 },
          {
            key: 'ack',
            label: 'স্বীকৃতি',
            priority: 2,
            cell: (r) =>
              r.ack_by ? (
                <span className="text-xs text-navy/60">{r.ack_by}</span>
              ) : r.resolved_at ? (
                '—'
              ) : (
                <PermissionGate roles={['admin', 'noc']}>
                  <Button
                    variant="ghost"
                    isLoading={ack.isPending && ack.variables === r.id}
                    onClick={() =>
                      ack.mutate(r.id, {
                        onSuccess: () => toast('success', 'অ্যালার্ট স্বীকৃত হয়েছে'),
                        onError: () => toast('danger', 'স্বীকৃতি ব্যর্থ হয়েছে'),
                      })
                    }
                  >
                    স্বীকার করুন
                  </Button>
                </PermissionGate>
              ),
          },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage={tab === 'open' ? 'কোনো খোলা অ্যালার্ট নেই' : 'কোনো অ্যালার্ট নেই'}
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
