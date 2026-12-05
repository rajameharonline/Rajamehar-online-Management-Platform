import { useParams } from 'react-router-dom';

import { DateTimeText, Money } from '../../components/ui/format';
import { ErrorState, Skeleton } from '../../components/ui/States';
import { usePayment } from '../payments/usePayment';
import PrintShell, { Field } from './PrintShell';

const METHOD: Record<string, string> = { cash: 'নগদ', bkash: 'বিকাশ', nagad: 'নগদ (মোবাইল)', bank: 'ব্যাংক', wallet: 'ওয়ালেট' };

/** Printable money receipt: `/payments/:id/receipt`. Only successful payments get a receipt. */
export default function ReceiptPrintPage() {
  const { id = '' } = useParams();
  const { data: p, isLoading, error } = usePayment(id);

  if (isLoading) return <Skeleton rows={6} />;
  if (error || !p) return <ErrorState message="পেমেন্ট পাওয়া যায়নি" />;
  if (p.status !== 'success') return <ErrorState message="শুধু সফল পেমেন্টের রসিদ দেওয়া যায়" />;

  return (
    <PrintShell title="মানি রসিদ" backTo={`/payments/${p.id}`}>
      <section className="mb-6 grid gap-6 sm:grid-cols-2 print:grid-cols-2">
        <div className="space-y-1">
          <div className="mb-1 text-xs font-semibold uppercase text-navy/50">গ্রাহক</div>
          <div className="text-base font-semibold">{p.customer_name}</div>
          <Field label="কোড">{p.customer_code}</Field>
          {p.customer_phone && <Field label="ফোন">{p.customer_phone}</Field>}
        </div>
        <div className="space-y-1">
          <Field label="রসিদ নং">{p.id.slice(0, 8).toUpperCase()}</Field>
          <Field label="সময়"><DateTimeText value={p.paid_at} /></Field>
          <Field label="মাধ্যম">{METHOD[p.method] ?? p.method}</Field>
          {p.trx_id && <Field label="TrxID">{p.trx_id}</Field>}
          {p.received_by && <Field label="গ্রহণকারী">{p.received_by}</Field>}
        </div>
      </section>
      <div className="mb-6 flex items-center justify-between rounded-md border border-navy/20 px-4 py-3 text-base">
        <span>গৃহীত টাকার পরিমাণ</span>
        <span className="text-lg font-semibold"><Money value={p.amount} /></span>
      </div>
      {(p.allocations ?? []).length > 0 && (
        <section>
          <div className="mb-1 text-xs font-semibold text-navy/70">যে ইনভয়েসে জমা হয়েছে</div>
          {(p.allocations ?? []).map((a) => (
            <div key={a.invoice} className="flex justify-between border-b border-navy/10 py-1.5">
              <span>{a.invoice_no}</span>
              <Money value={a.amount} />
            </div>
          ))}
        </section>
      )}
      {p.note && <p className="mt-4 text-xs text-navy/70">নোট: {p.note}</p>}
    </PrintShell>
  );
}
