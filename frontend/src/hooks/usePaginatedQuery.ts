/** Server data goes through TanStack Query (cache/retry/loading); UI state (page, search)
 * stays local (PRD §11.1). */
import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';

import { api } from '../api/client';
import type { Paginated } from '../types';

export function usePaginatedQuery<T>(key: string, basePath: string, extraParams: Record<string, string> = {}) {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const params = new URLSearchParams({ page: String(page), ...(search && { search }), ...extraParams });
  const query = useQuery({
    queryKey: [key, page, search, extraParams],
    queryFn: () => api<Paginated<T>>(`${basePath}?${params.toString()}`),
  });
  return {
    rows: query.data?.results ?? [],
    count: query.data?.count ?? 0,
    isLoading: query.isLoading,
    error: query.error as Error | null,
    page,
    setPage: (p: number) => setPage(p),
    search,
    setSearch: (s: string) => {
      setSearch(s);
      setPage(1);
    },
    refetch: query.refetch,
  };
}
