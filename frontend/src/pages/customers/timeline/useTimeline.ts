import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../../api/client';
import type { Paginated } from '../../../types';
import type { CallLog, TimelineItem } from '../../../types/crm';

/** Pages by `before` = the oldest item's time; an empty page ends it. */
export function useTimeline(customerId: string) {
  return useInfiniteQuery({
    queryKey: ['timeline', customerId],
    initialPageParam: '',
    queryFn: ({ pageParam }) =>
      api<TimelineItem[]>(
        `/crm/customers/${customerId}/timeline/${pageParam ? `?before=${encodeURIComponent(pageParam)}` : ''}`,
      ),
    getNextPageParam: (last) => (last.length < 100 ? undefined : last[last.length - 1].at),
  });
}

export interface NewCall {
  customer: string;
  direction: CallLog['direction'];
  summary: string;
  follow_up_at: string | null;
}

export function useLogCall() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: NewCall) => api<CallLog>('/crm/calls/', { method: 'POST', body }),
    onSuccess: (call) => {
      qc.invalidateQueries({ queryKey: ['timeline', call.customer] });
      qc.invalidateQueries({ queryKey: ['follow-ups'] });
    },
  });
}

export function useDueFollowUps() {
  return useQuery({
    queryKey: ['follow-ups'],
    queryFn: () => api<Paginated<CallLog>>('/crm/calls/?follow_up=due'),
  });
}

export function useFollowUpDone() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api<CallLog>(`/crm/calls/${id}/done/`, { method: 'POST' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['follow-ups'] }),
  });
}
