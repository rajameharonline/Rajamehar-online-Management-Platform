import { useParams } from 'react-router-dom';

import { ApiError } from '../../api/client';
import Button from '../../components/ui/Button';
import { DateText, Money } from '../../components/ui/format';
import { ErrorState, Skeleton } from '../../components/ui/States';
import StatusBadge from '../../components/ui/StatusBadge';
import PublicShell from './PublicShell';
import { usePublicCheckout, usePublicInvoice } from './usePublicPay';

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex justify-between border-b border-navy/5 py-2 text-sm">
      <span className="text-navy/60">{label}</span>
      <span className="font-medium text-navy">{children}</span>
    </div>
  );
}

export default function PublicPayPage() {
  const { token = '' } = useParams();
  const { data: inv, isLoading, error } = usePublicInvoice(token);
  const checkout = usePublicCheckout(token);

  if (isLoading)
    return (
      <PublicShell>
        <Skeleton rows={4} />
      </PublicShell>
    );
  if (error || !inv) {
    const gone = error instanceof ApiError && error.status === 410;
    return (
      <PublicShell>
        <ErrorState
          message={gone ? 'এই লিংকের মেয়াদ শেষ বা বাতিল করা হয়েছে। নতুন লিংকের জন্য আমাদের সাথে যোগাযোগ করুন।' : 'লিংকটি সঠিক নয়।'}
        />
      </PublicShell>
    );
  }

  const due = Number(inv.amount_due) > 0;
  const pay = () =>
    checkout.mutate(undefined, { onSuccess: ({ bkash_url }) => window.location.assign(bkash_url) });

  return (
    <PublicShell>
      <h1 className="mb-4 text-center text-lg font-semibold text-navy">বিল পরিশোধ</h1>
      <Row label="গ্রাহক">
        {inv.customer_name} ({inv.customer_code})
      </Row>
      <Row label="ইনভয়েস">{inv.invoice_no}</Row>
      <Row label="মাস">
        <DateText value={inv.period_month} />
      </Row>
      <Row label="মোট">
        <Money value={inv.total} />
      </Row>
      <Row label="অবস্থা">
        <StatusBadge status={inv.status} />
      </Row>
      <div className="my-4 rounded-lg bg-primary-200/20 p-4 text-center">
        <div className="text-xs text-navy/60">পরিশোধযোগ্য</div>
        <div className="text-2xl font-semibold text-navy">
          <Money value={inv.amount_due} />
        </div>
      </div>
      {due ? (
        <>
          <Button className="w-full justify-center" isLoading={checkout.isPending} onClick={pay}>
            bKash দিয়ে পরিশোধ করুন
          </Button>
          {checkout.isError && (
            <p className="mt-2 text-center text-sm text-danger">
              {checkout.error instanceof ApiError && checkout.error.status === 409
                ? 'বিলটি ইতিমধ্যে পরিশোধিত।'
                : 'bKash এখন পাওয়া যাচ্ছে না, কিছুক্ষণ পরে আবার চেষ্টা করুন।'}
            </p>
          )}
          <p className="mt-3 text-center text-xs text-navy/50">
            লিংকের মেয়াদ: <DateText value={inv.expires_at} />
          </p>
        </>
      ) : (
        <p className="text-center text-sm text-success-text">এই বিলটি পরিশোধিত হয়েছে। ধন্যবাদ!</p>
      )}
    </PublicShell>
  );
}
