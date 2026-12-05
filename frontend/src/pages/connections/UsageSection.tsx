import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { api } from '../../api/client';
import UsageBars from '../../components/charts/UsageBars';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import { TextInput } from '../../components/ui/FormField';
import { ErrorState, Skeleton } from '../../components/ui/States';
import { BytesText, formatBytes } from '../../components/ui/format';
import type { ConnectionUsage } from '../../types';

const thisMonth = () => new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Dhaka' }).slice(0, 7);
const bnDay = (iso: string, opts: Intl.DateTimeFormatOptions) =>
  new Date(`${iso}T00:00:00`).toLocaleDateString('bn-BD', opts);

/** PRD §5.2 P0: monthly usage + daily traffic graph from RADIUS accounting. */
export default function UsageSection({ connectionId }: { connectionId: string }) {
  const [month, setMonth] = useState(thisMonth());
  const [asTable, setAsTable] = useState(false);
  const { data, isLoading, error } = useQuery({
    queryKey: ['usage', connectionId, month],
    queryFn: () => api<ConnectionUsage>(`/monitoring/usage/${connectionId}/?month=${month}`),
    enabled: !!month,
  });

  return (
    <div className="mt-6 rounded-lg border border-navy/10 bg-white p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-sm font-semibold text-navy">
          ডাটা ব্যবহার
          {data && (
            <span className="ml-2 font-normal text-navy/70">
              মোট {formatBytes(data.bytes_in + data.bytes_out)} (↓ {formatBytes(data.bytes_out)} · ↑ {formatBytes(data.bytes_in)})
            </span>
          )}
        </h2>
        <div className="flex items-center gap-2">
          <TextInput type="month" value={month} max={thisMonth()} onChange={(e) => setMonth(e.target.value)} className="w-40" />
          <Button variant="ghost" onClick={() => setAsTable((v) => !v)}>
            {asTable ? 'গ্রাফ' : 'তালিকা'}
          </Button>
        </div>
      </div>
      {isLoading && <Skeleton rows={3} />}
      {error && <ErrorState message="ব্যবহারের তথ্য আনা যায়নি" />}
      {data &&
        (asTable ? (
          <DataTable
            columns={[
              { key: 'day', label: 'তারিখ', priority: 1, cell: (r) => bnDay(r.day, { day: 'numeric', month: 'short' }) },
              { key: 'bytes_out', label: 'ডাউনলোড', align: 'right', priority: 1, cell: (r) => <BytesText value={r.bytes_out} /> },
              { key: 'bytes_in', label: 'আপলোড', align: 'right', priority: 1, cell: (r) => <BytesText value={r.bytes_in} /> },
            ]}
            rows={[...data.daily].reverse()}
            isLoading={false}
            error={null}
            rowKey={(r) => r.day}
            emptyMessage="কোনো তথ্য নেই"
          />
        ) : (
          <UsageBars
            bars={data.daily.map((d) => ({
              label: bnDay(d.day, { day: 'numeric' }),
              title: bnDay(d.day, { day: 'numeric', month: 'long' }),
              download: d.bytes_out,
              upload: d.bytes_in,
            }))}
          />
        ))}
    </div>
  );
}
