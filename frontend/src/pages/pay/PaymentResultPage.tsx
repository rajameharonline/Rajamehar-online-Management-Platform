import { useSearchParams } from 'react-router-dom';

import StatusBadge from '../../components/ui/StatusBadge';
import PublicShell from './PublicShell';

const MESSAGES: Record<string, string> = {
  success: 'আপনার পেমেন্ট সফল হয়েছে। ধন্যবাদ!',
  pending: 'পেমেন্ট যাচাই করা হচ্ছে। কয়েক মিনিটের মধ্যে নিশ্চিত হবে।',
  cancel: 'পেমেন্ট বাতিল করা হয়েছে। চাইলে লিংক থেকে আবার চেষ্টা করুন।',
  failure: 'পেমেন্ট সম্পন্ন হয়নি। চাইলে লিংক থেকে আবার চেষ্টা করুন।',
};

/** bKash redirects here via the backend callback; `status` is display-only — settlement already
 * happened (or not) server-side after verifying with bKash. */
export default function PaymentResultPage() {
  const [params] = useSearchParams();
  const raw = params.get('status') ?? 'unknown';
  const status = raw in MESSAGES ? raw : 'pending';
  const badge = status === 'failure' ? 'failed' : status;

  return (
    <PublicShell>
      <div className="text-center">
        <StatusBadge status={badge} />
        <p className="mt-4 text-sm text-navy">{MESSAGES[status]}</p>
      </div>
    </PublicShell>
  );
}
