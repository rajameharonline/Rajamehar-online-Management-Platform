import { Link } from 'react-router-dom';

import StatusBadge from '../../components/ui/StatusBadge';
import type { Column } from '../../components/table/types';
import type { Customer } from '../../types';

export const customerColumns: Column<Customer>[] = [
  {
    key: 'customer_code',
    label: 'কোড',
    priority: 1,
    cell: (row) => (
      <Link to={`/customers/${row.id}`} className="text-primary hover:underline">
        {row.customer_code}
      </Link>
    ),
  },
  { key: 'name', label: 'নাম', priority: 1 },
  { key: 'status', label: 'অবস্থা', priority: 1, cell: (row) => <StatusBadge status={row.status} /> },
  { key: 'phone', label: 'ফোন', priority: 2 },
];
