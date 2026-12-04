import type { Customer } from '../../../types';

export default function CustomerInfoTab({ customer }: { customer: Customer }) {
  return (
    <dl className="grid max-w-md grid-cols-2 gap-3 text-sm">
      <dt className="text-navy/50">ইমেইল</dt>
      <dd>{customer.email || '—'}</dd>
      <dt className="text-navy/50">ঠিকানা</dt>
      <dd>{customer.address || '—'}</dd>
    </dl>
  );
}
