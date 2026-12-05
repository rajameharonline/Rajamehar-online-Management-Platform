import { useState } from 'react';
import { Link } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import { FormField, TextInput } from '../../components/ui/FormField';
import StatCard from '../../components/ui/StatCard';
import { ErrorState, Skeleton } from '../../components/ui/States';
import OfflineConnectionsTable from './OfflineConnectionsTable';
import { connectionsCsv, formatMinutes, useDowntimeReport } from './useDowntimeReport';

const iso = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const pct = (v: number) => `${v.toFixed(3)}%`;
const bn = (v: number) => v.toLocaleString('bn-BD');

/** PRD §5.2 P1: downtime (PON outages) and ticket SLA for a period. */
export default function DowntimeReportPage() {
  const today = new Date();
  const [start, setStart] = useState(iso(new Date(today.getFullYear(), today.getMonth(), 1)));
  const [end, setEnd] = useState(iso(today));
  const { data: r, isLoading, error } = useDowntimeReport(start, end);

  const download = () => {
    if (!r) return;
    const url = URL.createObjectURL(new Blob([connectionsCsv(r)], { type: 'text/csv;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = `downtime-${start}-${end}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div>
      <PageHeader title="ডাউনটাইম ও SLA রিপোর্ট" />
      <div className="mb-4 flex flex-wrap items-end gap-3">
        <FormField label="শুরু">
          <TextInput type="date" value={start} max={end} onChange={(e) => setStart(e.target.value)} />
        </FormField>
        <FormField label="শেষ">
          <TextInput type="date" value={end} min={start} onChange={(e) => setEnd(e.target.value)} />
        </FormField>
        <Button variant="secondary" disabled={!r || r.connections.length === 0} onClick={download}>
          CSV ডাউনলোড
        </Button>
      </div>
      {isLoading && <Skeleton rows={6} />}
      {error && <ErrorState message="রিপোর্ট আনা যায়নি" />}
      {r && (
        <>
          <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              label="আউটেজ"
              value={r.summary.incidents.toLocaleString('bn-BD')}
              trend={r.summary.ongoing ? `${r.summary.ongoing.toLocaleString('bn-BD')}টি চলমান` : undefined}
            />
            <StatCard label="মোট আউটেজ সময়" value={formatMinutes(r.summary.outage_minutes)} />
            <StatCard label="প্রভাবিত সংযোগ" value={r.summary.affected_connections.toLocaleString('bn-BD')} />
            <StatCard
              label="টিকেট SLA পূরণ"
              value={r.tickets.met_pct === null ? '—' : `${r.tickets.met_pct.toLocaleString('bn-BD')}%`}
              trend={`${bn(r.tickets.met)} পূরণ · ${bn(r.tickets.breached)} লঙ্ঘন · ${bn(r.tickets.pending)} অপেক্ষমাণ`}
            />
          </div>
          <h2 className="mb-2 text-sm font-semibold text-navy">PON পোর্ট অনুযায়ী</h2>
          <DataTable
            columns={[
              {
                key: 'port',
                label: 'OLT / পোর্ট',
                priority: 1,
                cell: (p) => (
                  <Link to={`/network/devices/${p.device}`} className="text-primary hover:underline">
                    {p.device_name} · PON{p.port_no}
                  </Link>
                ),
              },
              { key: 'availability_pct', label: 'প্রাপ্যতা', align: 'right', priority: 1, cell: (p) => pct(p.availability_pct) },
              { key: 'downtime_minutes', label: 'ডাউনটাইম', align: 'right', priority: 1, cell: (p) => formatMinutes(p.downtime_minutes) },
              { key: 'incidents', label: 'আউটেজ', align: 'right', priority: 2 },
              { key: 'affected_onus', label: 'প্রভাবিত ONU', align: 'right', priority: 3 },
            ]}
            rows={r.ports}
            isLoading={false}
            error={null}
            rowKey={(p) => `${p.device}-${p.port_no}`}
            emptyMessage="এই সময়ে কোনো আউটেজ নেই"
          />
          <h2 className="mb-2 mt-6 text-sm font-semibold text-navy">সবচেয়ে বেশি ক্ষতিগ্রস্ত সংযোগ</h2>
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
              { key: 'downtime_minutes', label: 'ডাউনটাইম', align: 'right', priority: 1, cell: (c) => formatMinutes(c.downtime_minutes) },
              { key: 'availability_pct', label: 'প্রাপ্যতা', align: 'right', priority: 2, cell: (c) => pct(c.availability_pct) },
              { key: 'incidents', label: 'আউটেজ', align: 'right', priority: 3 },
            ]}
            rows={r.connections}
            isLoading={false}
            error={null}
            rowKey={(c) => c.connection}
            emptyMessage="কোনো সংযোগ প্রভাবিত হয়নি"
          />
          <OfflineConnectionsTable rows={r.offline} />
        </>
      )}
    </div>
  );
}
