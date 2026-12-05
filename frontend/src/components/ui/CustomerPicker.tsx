/** Search-as-you-type customer picker: used anywhere a form needs to attach a customer
 * (connections, tickets) without listing every customer. */
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { api } from '../../api/client';
import type { Customer, Paginated } from '../../types';
import { TextInput } from './FormField';

interface Props {
  value: Customer | null;
  onChange: (customer: Customer | null) => void;
}

export default function CustomerPicker({ value, onChange }: Props) {
  const [term, setTerm] = useState('');
  const { data, isFetching } = useQuery({
    queryKey: ['customer-picker', term],
    queryFn: () => api<Paginated<Customer>>(`/customers/?search=${encodeURIComponent(term)}&page=1`),
    enabled: term.length >= 2,
  });

  if (value) {
    return (
      <div className="flex items-center justify-between rounded-md border border-navy/15 bg-surface-muted px-3 py-2 text-sm">
        <span>
          {value.name} · {value.customer_code}
        </span>
        <button type="button" className="text-xs text-primary underline" onClick={() => onChange(null)}>
          বদলান
        </button>
      </div>
    );
  }

  return (
    <div className="relative">
      <TextInput
        value={term}
        onChange={(e) => setTerm(e.target.value)}
        placeholder="গ্রাহকের নাম, কোড বা ফোন দিয়ে খুঁজুন…"
      />
      {term.length >= 2 && (
        <div className="absolute z-10 mt-1 w-full rounded-md border border-navy/10 bg-white shadow-md">
          {isFetching && <div className="p-2 text-xs text-navy/50">খুঁজছে…</div>}
          {!isFetching && data?.results.length === 0 && (
            <div className="p-2 text-xs text-navy/50">কোনো গ্রাহক পাওয়া যায়নি</div>
          )}
          {data?.results.map((c) => (
            <button
              key={c.id}
              type="button"
              className="block w-full px-3 py-2 text-left text-sm hover:bg-primary-200/20"
              onClick={() => onChange(c)}
            >
              {c.name} · {c.customer_code} · {c.phone}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
