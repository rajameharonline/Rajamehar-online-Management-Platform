import { useState } from 'react';
import { useParams } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import Button from '../../components/ui/Button';
import CustomerPicker from '../../components/ui/CustomerPicker';
import PermissionGate from '../../components/ui/PermissionGate';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import { useToast } from '../../components/ui/Toast';
import type { Customer } from '../../types';
import { useConvertLead, useLead } from './useLead';
import WorkOrdersSection from '../work-orders/WorkOrdersSection';

export default function LeadDetailPage() {
  const { id = '' } = useParams();
  const { data: lead, isLoading, error } = useLead(id);
  const convert = useConvertLead(id);
  const toast = useToast();
  const [customer, setCustomer] = useState<Customer | null>(null);

  if (isLoading) return <Skeleton rows={5} />;
  if (error || !lead) return <ErrorState message="লিড পাওয়া যায়নি" />;

  return (
    <div>
      <PageHeader title={lead.name} breadcrumbs={['লিড']} />
      <div className="mb-4 flex flex-wrap gap-6 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <div>
          <div className="text-xs text-navy/50">ফোন</div>
          <div className="font-medium">{lead.phone}</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">উৎস</div>
          <div className="font-medium">{lead.source || '—'}</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">অবস্থা</div>
          <StatusBadge status={lead.status} />
        </div>
      </div>
      {lead.status !== 'converted' && (
        <PermissionGate roles={['admin', 'billing', 'support']}>
          <div className="max-w-md rounded-lg border border-navy/10 bg-white p-4">
            <h2 className="mb-2 text-sm font-semibold text-navy">গ্রাহকে রূপান্তর করুন</h2>
            <div className="flex items-end gap-2">
              <div className="flex-1">
                <CustomerPicker value={customer} onChange={setCustomer} />
              </div>
              <Button
                disabled={!customer}
                isLoading={convert.isPending}
                onClick={() =>
                  customer &&
                  convert.mutate(customer, {
                    onSuccess: () => toast('success', 'রূপান্তর সম্পন্ন হয়েছে'),
                    onError: () => toast('danger', 'ব্যর্থ হয়েছে'),
                  })
                }
              >
                রূপান্তর করুন
              </Button>
            </div>
          </div>
        </PermissionGate>
      )}
      <WorkOrdersSection leadId={lead.id} defaultKind="survey" />
    </div>
  );
}
