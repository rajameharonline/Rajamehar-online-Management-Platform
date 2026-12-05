import { Link, useParams } from 'react-router-dom';

import PageHeader from '../../../components/layout/PageHeader';
import DataTable from '../../../components/table/DataTable';
import Button from '../../../components/ui/Button';
import ConnectionPicker from '../../../components/ui/ConnectionPicker';
import { DateText, DbmText, MacText } from '../../../components/ui/format';
import { ErrorState, Skeleton } from '../../../components/ui/States';
import StatusBadge from '../../../components/ui/StatusBadge';
import { useToast } from '../../../components/ui/Toast';
import { useBindOnu, useOnu, useOnuSignal } from './useOnus';

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <div className="text-xs text-navy/50">{label}</div>
      <div className="font-medium">{children}</div>
    </div>
  );
}

export default function OnuDetailPage() {
  const { id = '' } = useParams();
  const { data: onu, isLoading, error } = useOnu(id);
  const signal = useOnuSignal(id);
  const bind = useBindOnu(id);
  const toast = useToast();

  if (isLoading) return <Skeleton rows={5} />;
  if (error || !onu) return <ErrorState message="ONU পাওয়া যায়নি" />;

  const setConnection = (connection: string | null, ok: string) =>
    bind.mutate(connection, {
      onSuccess: () => toast('success', ok),
      onError: () => toast('danger', 'সংরক্ষণ ব্যর্থ হয়েছে'),
    });

  return (
    <div>
      <PageHeader title={onu.serial} breadcrumbs={['ONU']} />
      <div className="mb-4 flex flex-wrap gap-6 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <Field label="অবস্থা">
          <StatusBadge status={onu.status} />
        </Field>
        <Field label="Rx">
          <DbmText value={onu.rx_power_dbm} /> {onu.signal === 'low' && <StatusBadge status="signal_low" />}
        </Field>
        <Field label="Tx">
          <DbmText value={onu.tx_power_dbm} />
        </Field>
        <Field label="OLT / পোর্ট">
          {onu.device ? (
            <Link to={`/network/devices/${onu.device}`} className="text-primary hover:underline">
              {onu.device_name} · PON{onu.port_no} · {onu.onu_index}
            </Link>
          ) : (
            '—'
          )}
        </Field>
        <Field label="MAC">{onu.mac ? <MacText value={onu.mac} /> : '—'}</Field>
        <Field label="মডেল">{onu.model || '—'}</Field>
        <Field label="শেষ পোল">
          <DateText value={onu.last_polled_at} />
        </Field>
      </div>
      {onu.status === 'unknown' && (
        <p className="mb-4 text-xs text-navy/60">
          OLT-এর শেষ পোল ব্যর্থ হয়েছে বা ONU আর তালিকায় নেই — নিচের মানগুলো শেষ সফল পোলের।
        </p>
      )}

      <section className="mb-6 rounded-lg border border-navy/10 bg-white p-4">
        <h2 className="mb-2 text-sm font-semibold text-navy">সংযোগ</h2>
        {onu.connection ? (
          <div className="flex flex-wrap items-center gap-3 text-sm">
            <Link to={`/connections/${onu.connection}`} className="text-primary hover:underline">
              {onu.connection_username}
            </Link>
            <Button variant="ghost" isLoading={bind.isPending} onClick={() => setConnection(null, 'সংযোগ বিচ্ছিন্ন করা হয়েছে')}>
              সরিয়ে দিন
            </Button>
          </div>
        ) : (
          <div className="max-w-md">
            <ConnectionPicker onPick={(c) => setConnection(c.id, 'ONU সংযোগের সাথে যুক্ত হয়েছে')} />
          </div>
        )}
      </section>

      <h2 className="mb-2 text-sm font-semibold text-navy">সিগন্যাল ইতিহাস</h2>
      <DataTable
        columns={[
          { key: 'sampled_at', label: 'সময়', priority: 1, cell: (r) => <DateText value={r.sampled_at} /> },
          { key: 'status', label: 'অবস্থা', priority: 1, cell: (r) => <StatusBadge status={r.status} /> },
          { key: 'rx', label: 'Rx', align: 'right', priority: 1, cell: (r) => <DbmText value={r.rx_power_dbm} /> },
          { key: 'tx', label: 'Tx', align: 'right', priority: 2, cell: (r) => <DbmText value={r.tx_power_dbm} /> },
        ]}
        rows={signal.data ?? []}
        isLoading={signal.isLoading}
        error={signal.error as Error | null}
        rowKey={(r) => r.sampled_at}
        emptyMessage="এখনো কোনো নমুনা নেই"
      />
    </div>
  );
}
