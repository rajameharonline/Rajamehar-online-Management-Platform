import { useState } from 'react';
import { useSearchParams } from 'react-router-dom';

import PageHeader from '../../../components/layout/PageHeader';
import DataTable from '../../../components/table/DataTable';
import FilterBar from '../../../components/table/FilterBar';
import Pagination from '../../../components/table/Pagination';
import Tabs from '../../../components/ui/Tabs';
import { usePaginatedQuery } from '../../../hooks/usePaginatedQuery';
import type { Onu } from '../../../types';
import { onuColumns } from './onuColumns';

const FILTERS: Record<string, Record<string, string>> = {
  all: {},
  offline: { status: 'offline' },
  low: { signal: 'low' },
  unknown: { status: 'unknown' },
};

/** ONUs as last reported by the OLT poller. Optional `?device=<id>` from a device page. */
export default function OnusListPage() {
  const [params] = useSearchParams();
  const device = params.get('device');
  const [tab, setTab] = useState('all');
  const extra = { ...FILTERS[tab], ...(device ? { device } : {}) };
  const { rows, count, isLoading, error, page, setPage, search, setSearch } = usePaginatedQuery<Onu>(
    'onus',
    '/network/onus/',
    extra,
  );

  return (
    <div>
      <PageHeader title="ONU" breadcrumbs={device ? ['নেটওয়ার্ক ডিভাইস'] : undefined} />
      <Tabs
        items={[
          { value: 'all', label: 'সব' },
          { value: 'offline', label: 'অফলাইন' },
          { value: 'low', label: 'দুর্বল সিগন্যাল' },
          { value: 'unknown', label: 'অজানা' },
        ]}
        value={tab}
        onChange={(v) => {
          setTab(v);
          setPage(1);
        }}
      />
      <FilterBar search={search} onSearchChange={setSearch} />
      <DataTable
        columns={onuColumns}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো ONU নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
