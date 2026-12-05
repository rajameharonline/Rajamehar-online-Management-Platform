/** Search-as-you-type connection picker (by PPPoE username, customer name or code). */
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { api } from '../../api/client';
import type { Connection, Paginated } from '../../types';
import { TextInput } from './FormField';

export default function ConnectionPicker({ onPick }: { onPick: (c: Connection) => void }) {
  const [term, setTerm] = useState('');
  const { data, isFetching } = useQuery({
    queryKey: ['connection-picker', term],
    queryFn: () => api<Paginated<Connection>>(`/connections/?search=${encodeURIComponent(term)}&page=1`),
    enabled: term.length >= 2,
  });

  return (
    <div className="relative">
      <TextInput value={term} onChange={(e) => setTerm(e.target.value)} placeholder="PPPoE ইউজার বা গ্রাহক দিয়ে খুঁজুন…" />
      {term.length >= 2 && (
        <div className="absolute z-10 mt-1 w-full rounded-md border border-navy/10 bg-white shadow-md">
          {isFetching && <div className="p-2 text-xs text-navy/50">খুঁজছে…</div>}
          {!isFetching && data?.results.length === 0 && (
            <div className="p-2 text-xs text-navy/50">কোনো সংযোগ পাওয়া যায়নি</div>
          )}
          {data?.results.map((c) => (
            <button
              key={c.id}
              type="button"
              className="block w-full px-3 py-2 text-left text-sm hover:bg-primary-200/20"
              onClick={() => {
                onPick(c);
                setTerm('');
              }}
            >
              {c.pppoe_username ?? c.static_ip ?? c.id} · {c.type}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
