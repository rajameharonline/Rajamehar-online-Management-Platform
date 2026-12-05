import { Link, useNavigate } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import Pagination from '../../components/table/Pagination';
import DataTable from '../../components/table/DataTable';
import Button from '../../components/ui/Button';
import Icon from '../../components/ui/Icon';
import PermissionGate from '../../components/ui/PermissionGate';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePaginatedQuery } from '../../hooks/usePaginatedQuery';
import type { Plan } from '../../types';

export default function PlansListPage() {
  const navigate = useNavigate();
  const { rows, count, isLoading, error, page, setPage } = usePaginatedQuery<Plan>('plans', '/plans/');

  return (
    <div>
      <PageHeader
        title="প্ল্যান"
        actions={
          <PermissionGate roles={['admin', 'billing']}>
            <Button leftIcon={<Icon name="plus" size={16} />} onClick={() => navigate('/plans/new')}>
              নতুন প্ল্যান
            </Button>
          </PermissionGate>
        }
      />
      <DataTable
        columns={[
          {
            key: 'name',
            label: 'নাম',
            cell: (r) => (
              <Link to={`/plans/${r.id}`} className="text-primary hover:underline">
                {r.name}
              </Link>
            ),
          },
          { key: 'download_kbps', label: 'গতি (kbps)', align: 'right', cell: (r) => `${r.download_kbps}/${r.upload_kbps}` },
          { key: 'billing_type', label: 'বিলিং' },
          { key: 'is_active', label: 'অবস্থা', cell: (r) => <StatusBadge status={r.is_active ? 'active' : 'suspended'} /> },
        ]}
        rows={rows}
        isLoading={isLoading}
        error={error}
        rowKey={(r) => String(r.id)}
        emptyMessage="কোনো প্ল্যান নেই"
      />
      <Pagination page={page} pageSize={25} count={count} onChange={setPage} />
    </div>
  );
}
