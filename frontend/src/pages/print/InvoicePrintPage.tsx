import { useParams } from 'react-router-dom';

import { DateText, Money } from '../../components/ui/format';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import { useInvoice } from '../invoices/useInvoice';
import PrintShell, { Field } from './PrintShell';

const ROW = 'grid grid-cols-[1fr_4rem_7rem_7rem] gap-2 py-1.5';

/** Printable invoice: `/invoices/:id/print`. Lines use a div grid, not DataTable — a print
 * sheet is narrower than DataTable's `md` breakpoint and would otherwise render as cards. */
export default function InvoicePrintPage() {
  const { id = '' } = useParams();
  const { data: inv, isLoading, error } = useInvoice(id);

  if (isLoading) return <Skeleton rows={6} />;
  if (error || !inv) return <ErrorState message="ইনভয়েস পাওয়া যায়নি" />;
  const due = Number(inv.total) - Number(inv.paid_amount);

  return (
    <PrintShell title="ইনভয়েস" backTo={`/invoices/${inv.id}`}>
      <section className="mb-6 grid gap-6 sm:grid-cols-2 print:grid-cols-2">
        <div className="space-y-1">
          <div className="mb-1 text-xs font-semibold uppercase text-navy/50">গ্রাহক</div>
          <div className="text-base font-semibold">{inv.customer_name}</div>
          <Field label="কোড">{inv.customer_code}</Field>
          {inv.customer_phone && <Field label="ফোন">{inv.customer_phone}</Field>}
          {inv.customer_address && <Field label="ঠিকানা">{inv.customer_address}</Field>}
          {inv.pppoe_username && <Field label="PPPoE">{inv.pppoe_username}</Field>}
        </div>
        <div className="space-y-1">
          <Field label="ইনভয়েস নং">{inv.invoice_no}</Field>
          <Field label="ইস্যুর তারিখ"><DateText value={inv.issued_at ?? null} /></Field>
          {inv.period_start && inv.period_end ? (
            <Field label="বিলিং সময়কাল">
              <DateText value={inv.period_start} /> – <DateText value={inv.period_end} />
            </Field>
          ) : (
            <Field label="বিলের মাস"><DateText value={inv.period_month} /></Field>
          )}
          <Field label="পরিশোধের শেষ দিন"><DateText value={inv.due_date} /></Field>
          <Field label="অবস্থা"><StatusBadge status={inv.status} /></Field>
        </div>
      </section>
      <section className="mb-6">
        <div className={`${ROW} border-b border-navy/30 text-xs font-semibold text-navy/70`}>
          <span>বিবরণ</span>
          <span className="text-right">পরিমাণ</span>
          <span className="text-right">একক মূল্য</span>
          <span className="text-right">টোটাল</span>
        </div>
        {(inv.lines ?? []).map((l, i) => (
          <div key={i} className={`${ROW} border-b border-navy/10`}>
            <span>{l.description}</span>
            <span className="text-right tabular-nums">{l.qty}</span>
            <span className="text-right"><Money value={l.unit_price} /></span>
            <span className="text-right"><Money value={l.amount} /></span>
          </div>
        ))}
      </section>
      <section className="ml-auto w-64 space-y-1">
        <Total label="সাবটোটাল" value={inv.subtotal} />
        <Total label="ভ্যাট" value={inv.vat} />
        {Number(inv.discount) > 0 && <Total label="ছাড়" value={`-${inv.discount}`} />}
        <Total label="মোট" value={inv.total} strong />
        <Total label="পরিশোধিত" value={inv.paid_amount} />
        <Total label="বকেয়া" value={String(Math.max(due, 0))} strong />
      </section>
    </PrintShell>
  );
}

function Total({ label, value, strong = false }: { label: string; value: string; strong?: boolean }) {
  return (
    <div className={`flex justify-between ${strong ? 'border-t border-navy/20 pt-1 font-semibold' : ''}`}>
      <span>{label}</span>
      <Money value={value} />
    </div>
  );
}
