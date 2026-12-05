import { useState } from 'react';

import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import PermissionGate from '../../components/ui/PermissionGate';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { WorkOrder, WorkOrderKind } from '../../types/crm';
import CreateWorkOrderDialog from './CreateWorkOrderDialog';
import { workOrderColumns } from './workOrderColumns';

/** Work orders of one ticket or lead, with a create button (ticket/lead detail pages). */
export default function WorkOrdersSection(props: { ticketId?: string; leadId?: number; defaultKind: WorkOrderKind }) {
  const [open, setOpen] = useState(false);
  const filter: Record<string, string> = props.ticketId ? { ticket: props.ticketId } : { lead: String(props.leadId) };
  const { rows, isLoading, error } = usePaginatedQuery<WorkOrder>('work-orders', '/crm/work-orders/', filter);
  return (
    <div className="mt-6">
      <div className="mb-2 flex items-center justify-between">
        <h2 className="text-sm font-semibold text-navy">ওয়ার্ক অর্ডার</h2>
        <PermissionGate roles={['admin', 'support', 'noc']}>
          <Button variant="secondary" onClick={() => setOpen(true)}>
            নতুন ওয়ার্ক অর্ডার
          </Button>
        </PermissionGate>
      </div>
      <DataTable
        columns={workOrderColumns.filter((c) => c.key !== 'who')}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(w) => w.id}
        emptyMessage="কোনো ওয়ার্ক অর্ডার নেই"
      />
      {open && <CreateWorkOrderDialog open onClose={() => setOpen(false)} {...props} />}
    </div>
  );
}
