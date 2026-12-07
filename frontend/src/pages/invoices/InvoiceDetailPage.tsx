import { Link, useParams } from 'react-router-dom';

import PageHeader from '../../components/layout/PageHeader';
import DataTable from '../../components/table/DataTable';
import { DateText, Money } from '../../components/ui/format';
import PermissionGate from '../../components/ui/PermissionGate';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import AdjustmentsSection from './AdjustmentsSection';
import PayLinksSection from './PayLinksSection';
import SendInvoiceButton from './SendInvoiceButton';
import { useInvoice } from './useInvoice';

export default function InvoiceDetailPage() {
  const { id = '' } = useParams();
  const { data: invoice, isLoading, error } = useInvoice(id);

  if (isLoading) return <Skeleton rows={5} />;
  if (error || !invoice) return <ErrorState message="ইনভয়েস পাওয়া যায়নি" />;

  return (
    <div>
      <PageHeader
        title={invoice.invoice_no}
        breadcrumbs={['ইনভয়েস']}
        actions={
          <div className="flex items-center gap-4">
            <PermissionGate roles={['admin', 'billing']}>
              <SendInvoiceButton invoiceId={invoice.id} />
            </PermissionGate>
            <Link to={`/invoices/${invoice.id}/print`} className="text-sm font-medium text-primary hover:underline">
              প্রিন্ট / PDF
            </Link>
          </div>
        }
      />
      <div className="mb-4 flex flex-wrap gap-6 rounded-lg border border-navy/10 bg-white p-4 text-sm">
        <div>
          <div className="text-xs text-navy/50">{invoice.period_start ? 'সময়কাল' : 'মাস'}</div>
          {invoice.period_start && invoice.period_end ? (
            <span>
              <DateText value={invoice.period_start} /> – <DateText value={invoice.period_end} />
            </span>
          ) : (
            <DateText value={invoice.period_month} />
          )}
        </div>
        <div>
          <div className="text-xs text-navy/50">মেয়াদ</div>
          <DateText value={invoice.due_date} />
        </div>
        <div>
          <div className="text-xs text-navy/50">অবস্থা</div>
          <StatusBadge status={invoice.status} />
        </div>
        <div>
          <div className="text-xs text-navy/50">সাবটোটাল</div>
          <Money value={invoice.subtotal} />
        </div>
        <div>
          <div className="text-xs text-navy/50">ভ্যাট</div>
          <Money value={invoice.vat} />
        </div>
        <div>
          <div className="text-xs text-navy/50">ছাড়</div>
          <Money value={invoice.discount} />
        </div>
        <div>
          <div className="text-xs text-navy/50">মোট</div>
          <Money value={invoice.total} />
        </div>
        <div>
          <div className="text-xs text-navy/50">পরিশোধিত</div>
          <Money value={invoice.paid_amount} />
        </div>
      </div>
      <h2 className="mb-2 text-sm font-semibold text-navy">লাইন আইটেম</h2>
      <DataTable
        columns={[
          { key: 'description', label: 'বিবরণ' },
          { key: 'qty', label: 'পরিমাণ', align: 'right' },
          { key: 'unit_price', label: 'একক মূল্য', align: 'right', cell: (r) => <Money value={r.unit_price} /> },
          { key: 'amount', label: 'টোটাল', align: 'right', cell: (r) => <Money value={r.amount} /> },
        ]}
        rows={invoice.lines ?? []}
        isLoading={false}
        error={null}
        rowKey={(r) => r.description}
        emptyMessage="কোনো লাইন আইটেম নেই"
      />
      <PayLinksSection invoiceId={invoice.id} payable={invoice.status === 'issued' || invoice.status === 'partial'} />
      <AdjustmentsSection invoiceId={invoice.id} />
    </div>
  );
}
