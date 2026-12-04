/** List template: PageHeader + FilterBar + DataTable + Pagination (PRD §12.4). */
import { useNavigate } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import FilterBar from '../../components/table/FilterBar';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Customer } from '../../types';
import { customerColumns } from './columns';

export default function CustomersListPage() {
  const navigate = useNavigate();
  const { rows, count, isLoading, error, page, setPage, search, setSearch } =
    usePaginatedQuery<Customer>('customers', '/customers/');

  return (
    <div>
      <PageHeader
        title="গ্রাহক"
        actions={
          <PermissionGate roles={['admin', 'billing']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => navigate('/customers/new')}>
              নতুন গ্রাহক
            </Button>
          </PermissionGate>
        }
      />
      <FilterBar search={search} onSearchChange={setSearch} />
      <DataTable
        columns={customerColumns}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => r.id}
        emptyMessage="কোনো গ্রাহক পাওয়া যায়নি"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
