import { Link } from 'react-router-dom';

import type { Column } from '../../components/table/types';
import StatusBadge from '../../components/ui/StatusBadge';
import { DateTimeText } from '../../components/ui/format';
import type { WorkOrder } from '../../types/crm';
import { KIND_LABEL } from './useWorkOrders';

export const workOrderColumns: Column<WorkOrder>[] = [
  {
    key: 'wo_no',
    label: 'নম্বর',
    priority: 1,
    cell: (w) => (
      <Link to={`/work-orders/${w.id}`} className="text-primary hover:underline">
        {w.wo_no}
      </Link>
    ),
  },
  { key: 'kind', label: 'ধরন', priority: 1, cell: (w) => KIND_LABEL[w.kind] },
  { key: 'status', label: 'অবস্থা', priority: 1, cell: (w) => <StatusBadge status={w.status} /> },
  { key: 'who', label: 'গ্রাহক / লিড', priority: 2, cell: (w) => w.customer_name ?? w.lead_name ?? '—' },
  { key: 'scheduled_at', label: 'সময়', priority: 2, cell: (w) => <DateTimeText value={w.scheduled_at} /> },
  { key: 'technician', label: 'টেকনিশিয়ান', priority: 3, cell: (w) => w.technician ?? '—' },
  { key: 'address', label: 'ঠিকানা', priority: 3, cell: (w) => w.address || '—' },
];
