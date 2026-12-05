import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router-dom';

import { api } from '../../api/client';
import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import { FormField, TextInput } from '../../components/ui/FormField';
import { BytesText } from '../../components/ui/format';
import type { TopUser } from '../../types';

const thisMonth = () => new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Dhaka' }).slice(0, 7);

/** PRD §5.2 P0 "টোপ ইউজার": connections with the most traffic in a month. */
export default function TopUsersPage() {
  const [month, setMonth] = useState(thisMonth());
  const { data, isLoading, error } = useQuery({
    queryKey: ['top-users', month],
    queryFn: () => api<TopUser[]>(`/monitoring/usage/top/?month=${month}&limit=50`),
    enabled: !!month,
  });
  return (
    <div>
      <PageHeader title="সর্বোচ্চ ডাটা ব্যবহারকারী" />
      <FormField label="মাস">
        <TextInput type="month" value={month} max={thisMonth()} onChange={(e) => setMonth(e.target.value)} className="mb-4 w-48" />
      </FormField>
      <DataTable
        columns={[
          { key: 'rank', label: '#', priority: 1, cell: (r) => ((data ?? []).indexOf(r) + 1).toLocaleString('bn-BD') },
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
          { key: 'customer_name', label: 'গ্রাহক', priority: 2 },
          { key: 'plan_name', label: 'প্ল্যান', priority: 3 },
          { key: 'bytes_out', label: 'ডাউনলোড', align: 'right', priority: 2, cell: (r) => <BytesText value={r.bytes_out} /> },
          { key: 'bytes_in', label: 'আপলোড', align: 'right', priority: 3, cell: (r) => <BytesText value={r.bytes_in} /> },
          { key: 'total', label: 'মোট', align: 'right', priority: 1, cell: (r) => <BytesText value={r.total} /> },
        ]}
        rows={data ?? []}
        isLoading={isLoading}
        error={error as Error | null}
        rowKey={(r) => r.connection}
        emptyMessage="এই মাসে কোনো ব্যবহারের তথ্য নেই"
      />
    </div>
  );
}
