import { useState } from 'react';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import Pagination from '../../components/table/Pagination';
import Button from '../../components/ui/Button';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import Tabs from '../../components/ui/Tabs';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { WorkOrder } from '../../types/crm';
import CreateWorkOrderDialog from './CreateWorkOrderDialog';
import { useIsFieldOnly } from './useWorkOrders';
import { workOrderColumns } from './workOrderColumns';

const today = () => new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Dhaka' });
const FILTERS: Record<string, () => Record<string, string>> = {
  open: () => ({ open: 'true' }),
  today: () => ({ date: today() }),
  done: () => ({ status: 'done' }),
  cancelled: () => ({ status: 'cancelled' }),
  all: () => ({}),
};

/** Field service list (PRD §4.3 P1). A technician sees only their own jobs (server-side). */
export default function WorkOrdersListPage() {
  const fieldOnly = useIsFieldOnly();
  const [tab, setTab] = useState('open');
  const [open, setOpen] = useState(false);
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<WorkOrder>(
    'work-orders',
    '/crm/work-orders/',
    FILTERS[tab](),
  );
  return (
    <div>
      <PageHeader
        title={fieldOnly ? 'আমার কাজ' : 'ওয়ার্ক অর্ডার'}
        actions={
          <PermissionGate roles={['admin', 'support', 'noc']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => setOpen(true)}>
              নতুন ওয়ার্ক অর্ডার
            </Button>
          </PermissionGate>
        }
      />
      <Tabs
        items={[
          { value: 'open', label: 'চলমান' },
          { value: 'today', label: 'আজ' },
          { value: 'done', label: 'সম্পন্ন' },
          { value: 'cancelled', label: 'বাতিল' },
          { value: 'all', label: 'সব' },
        ]}
        value={tab}
        onChange={(v) => {
          setTab(v);
          setPage(1);
        }}
      />
      <DataTable
        columns={workOrderColumns}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(w) => w.id}
        emptyMessage="কোনো ওয়ার্ক অর্ডার নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
      {open && <CreateWorkOrderDialog open onClose={() => setOpen(false)} />}
    </div>
  );
}
