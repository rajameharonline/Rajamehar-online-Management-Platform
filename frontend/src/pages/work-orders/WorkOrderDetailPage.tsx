import type { ReactNode } from 'react';
import { Link, useParams } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import { DateTimeText } from '../../components/ui/format';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import WorkOrderActions from './WorkOrderActions';
import { KIND_LABEL, useIsFieldOnly, useWorkOrder } from './useWorkOrders';

function Item({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div>
      <dt className="text-xs text-text-muted">{label}</dt>
      <dd className="text-sm text-navy">{children || '—'}</dd>
    </div>
  );
}

export default function WorkOrderDetailPage() {
  const { id = '' } = useParams();
  const { data: wo, isLoading, error } = useWorkOrder(id);
  const fieldOnly = useIsFieldOnly(); // technicians can't open customer/ticket pages: plain text
  if (isLoading) return <Skeleton rows={6} />;
  if (error || !wo) return <ErrorState message="ওয়ার্ক অর্ডার পাওয়া যায়নি" />;
  const link = (to: string, text: string | null) =>
    !text ? null : fieldOnly ? text : <Link to={to} className="text-primary hover:underline">{text}</Link>;
  const phone = wo.customer_phone ?? wo.lead_phone;

  return (
    <div>
      <PageHeader
        title={wo.wo_no}
        breadcrumbs={['ওয়ার্ক অর্ডার']}
        actions={<WorkOrderActions wo={wo} />}
      />
      <div className="mb-4 flex items-center gap-2">
        <StatusBadge status={wo.status} />
        <span className="text-sm text-navy">{KIND_LABEL[wo.kind]}</span>
      </div>
      <dl className="grid grid-cols-1 gap-4 rounded-lg border border-navy/10 bg-white p-5 sm:grid-cols-2 lg:grid-cols-3">
        <Item label="গ্রাহক">
          {wo.customer ? link(`/customers/${wo.customer}`, `${wo.customer_name} (${wo.customer_code})`) : null}
        </Item>
        <Item label="লিড">{wo.lead ? link(`/leads/${wo.lead}`, wo.lead_name) : null}</Item>
        <Item label="ফোন">{phone && <a href={`tel:${phone}`} className="text-primary">{phone}</a>}</Item>
        <Item label="ঠিকানা">{wo.address}</Item>
        <Item label="সংযোগ">{wo.connection ? link(`/connections/${wo.connection}`, wo.pppoe_username) : null}</Item>
        <Item label="টিকেট">{wo.ticket ? link(`/tickets/${wo.ticket}`, wo.ticket_no) : null}</Item>
        <Item label="টেকনিশিয়ান">{wo.technician}</Item>
        <Item label="নির্ধারিত সময়">{wo.scheduled_at && <DateTimeText value={wo.scheduled_at} />}</Item>
        <Item label="ONU">{wo.onu_serial}</Item>
        <Item label="শুরু">{wo.started_at && <DateTimeText value={wo.started_at} />}</Item>
        <Item label="সম্পন্ন">{wo.completed_at && <DateTimeText value={wo.completed_at} />}</Item>
        <Item label="তৈরি করেছেন">{wo.created_by}</Item>
      </dl>
      <div className="mt-4 space-y-3">
        <Item label="কাজের বিবরণ">
          <span className="whitespace-pre-line">{wo.description}</span>
        </Item>
        {wo.result && (
          <Item label="ফলাফল">
            <span className="whitespace-pre-line">{wo.result}</span>
          </Item>
        )}
        {wo.cancel_reason && <Item label="বাতিলের কারণ">{wo.cancel_reason}</Item>}
      </div>
    </div>
  );
}
