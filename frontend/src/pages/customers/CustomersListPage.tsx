/** List template: PageHeader + FilterBar + DataTable + Pagination (PRD §12.4). */
import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';

import { downloadFile } from '../../api/client';
import PageHeader from '../../components/layout/PageHeader';
import FilterBar from '../../components/table/FilterBar';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import Icon from '../../components/ui/Icon';
import ZoneSelect from '../../components/ui/ZoneSelect';
import PermissionGate from '../../components/ui/PermissionGate';
import { useToast } from '../../components/ui/Toast';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Customer } from '../../types';
import { customerColumns } from './columns';
import ImportCustomersDialog from './ImportCustomersDialog';

export default function CustomersListPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const zone = params.get('zone') ? Number(params.get('zone')) : null;
  const zoneParams = zone ? { zone: String(zone) } : undefined;
  const { rows, count, isLoading, error, page, setPage, search, setSearch } = usePaginatedQuery<Customer>(
    'customers',
    '/customers/',
    zoneParams,
  );
  const setZone = (id: number | null) => {
    setPage(1);
    setParams(id ? { zone: String(id) } : {});
  };
  const [importOpen, setImportOpen] = useState(false);
  const toast = useToast();
  const exportCsv = () => {
    const q = new URLSearchParams({ ...(search && { search }), ...zoneParams }).toString();
    downloadFile(`/customers/export/${q ? `?${q}` : ''}`, 'customers.csv').catch(() => toast('danger', 'এক্সপোর্ট ব্যর্থ হয়েছে'));
  };

  return (
    <div>
      <PageHeader
        title="গ্রাহক"
        actions={
          <div className="flex flex-wrap gap-2">
            <PermissionGate roles={['admin', 'billing']}>
              <Button variant="secondary" onClick={exportCsv}>
                CSV এক্সপোর্ট
              </Button>
            </PermissionGate>
            <PermissionGate roles={['admin']}>
              <Button variant="secondary" onClick={() => setImportOpen(true)}>
                CSV ইমপোর্ট
              </Button>
            </PermissionGate>
            <PermissionGate roles={['admin', 'billing']}>
              <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => navigate('/customers/new')}>
                নতুন গ্রাহক
              </Button>
            </PermissionGate>
          </div>
        }
      />
      <FilterBar search={search} onSearchChange={setSearch}>
        <div className="w-56">
          <ZoneSelect value={zone} onChange={setZone} emptyLabel="সব জোন" />
        </div>
      </FilterBar>
      <DataTable
        columns={customerColumns}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো গ্রাহক পাওয়া যায়নি"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
      <ImportCustomersDialog open={importOpen} onClose={() => setImportOpen(false)} />
    </div>
  );
}
