import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../../api/client';
import type { Paginated } from '../../../types';

export type DocumentKind = 'nid' | 'photo' | 'agreement' | 'other';

export interface CustomerDocument {
  id: string;
  kind: DocumentKind;
  original_name: string;
  content_type: string;
  size: number;
  note: string;
  uploaded_by: string;
  created_at: string;
}

export const KIND_LABEL: Record<DocumentKind, string> = {
  nid: 'NID',
  photo: 'ছবি',
  agreement: 'চুক্তিপত্র',
  other: 'অন্যান্য',
};

export function useDocuments(customerId: string) {
  return useQuery({
    queryKey: ['customer-documents', customerId],
    queryFn: () => api<Paginated<CustomerDocument>>(`/customers/documents/?customer=${customerId}`),
  });
}

export function useUploadDocument(customerId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ file, kind, note }: { file: File; kind: DocumentKind; note: string }) => {
      const form = new FormData();
      form.append('customer', customerId);
      form.append('kind', kind);
      form.append('note', note);
      form.append('file', file);
      return api<CustomerDocument>('/customers/documents/', { method: 'POST', body: form });
    },
    onSuccess: () => qc.invalidateQueries({ queryKey: ['customer-documents', customerId] }),
  });
}

export function useDeleteDocument(customerId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api<void>(`/customers/documents/${id}/`, { method: 'DELETE' }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['customer-documents', customerId] }),
  });
}
