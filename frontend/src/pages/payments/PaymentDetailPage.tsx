import { Link, useParams } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import { DateText, Money } from '../../components/ui/format';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import { usePayment } from './usePayment';

export default function PaymentDetailPage() {
  const { id = '' } = useParams();
  const { data: payment, isLoading, error } = usePayment(id);

  if (isLoading) return <Skeleton rows={5} />;
  if (error || !payment) return <ErrorState message="পেমেন্ট পাওয়া যায়নি" />;

  return (
    <div>
      <PageHeader
        title={`পেমেন্ট #${payment.id.slice(0, 8)}`}
        breadcrumbs={['পেমেন্ট']}
        actions={
          payment.status === 'success' && (
            <Link to={`/payments/${payment.id}/receipt`} className="text-sm font-medium text-primary hover:underline">
              রসিদ প্রিন্ট / PDF
            </Link>
          )
        }
      />
      <div className="mb-4 flex flex-wrap gap-6 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <div>
          <div className="text-xs text-navy/50">সময়</div>
          <DateText value={payment.paid_at} />
        </div>
        <div>
          <div className="text-xs text-navy/50">মাধ্যম</div>
          <div className="font-medium">{payment.method}</div>
        </div>
        <div>
          <div className="text-xs text-navy/50">পরিমাণ</div>
          <Money value={payment.amount} />
        </div>
        <div>
          <div className="text-xs text-navy/50">অবস্থা</div>
          <StatusBadge status={payment.status} />
        </div>
        {payment.received_by && (
          <div>
            <div className="text-xs text-navy/50">গ্রহণকারী</div>
            <div className="font-medium">{payment.received_by}</div>
          </div>
        )}
      </div>
      <h2 className="mb-2 text-sm font-semibold text-navy">বরাদ্দকৃত ইনভয়েস</h2>
      <DataTable
        columns={[
          {
            key: 'invoice_no',
            label: 'ইনভয়েস নং',
            cell: (r) => (
              <Link to={`/invoices/${r.invoice}`} className="text-primary hover:underline">
                {r.invoice_no}
              </Link>
            ),
          },
          { key: 'amount', label: 'পরিমাণ', align: 'right', cell: (r) => <Money value={r.amount} /> },
        ]}
        rows={payment.allocations ?? []}
        isLoading={false}
        error={null}
        rowKey={(r) => r.invoice}
        emptyMessage="কোনো বরাদ্দ নেই"
      />
    </div>
  );
}
