import { Link } from 'react-router-dom';

import StatusBadge from '../../components/ui/StatusBadge';
import type { Column } from '../../components/table/types';
import type { Customer } from '../../types';

export const customerColumns: Column<Customer>[] = [
  { key: 'customer_code', label: 'কোড', cell: (row) => <Link to={`/customers/${row.id}`} className="text-primary hover:underline">{row.customer_code}</Link> },
  { key: 'name', label: 'নাম' },
  { key: 'phone', label: 'ফোন' },
  { key: 'status', label: 'অবস্থা', cell: (row) => <StatusBadge status={row.status} /> },
];
