import { useState } from 'react';

import { ApiError } from '../../../api/client';
import Button from '../../../components/ui/Button';
import { FormField, Select, TextInput } from '../../../components/ui/FormField';
import { useToast } from '../../../components/ui/Toast';
import { type DocumentKind, KIND_LABEL, useUploadDocument } from './useDocuments';

export default function UploadDocumentForm({ customerId }: { customerId: string }) {
  const upload = useUploadDocument(customerId);
  const toast = useToast();
  const [file, setFile] = useState<File | null>(null);
  const [kind, setKind] = useState<DocumentKind>('nid');
  const [note, setNote] = useState('');
  const [inputKey, setInputKey] = useState(0);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    upload.mutate(
      { file, kind, note },
      {
        onSuccess: () => {
          toast('success', 'ডকুমেন্ট আপলোড হয়েছে');
          setFile(null);
          setNote('');
          setInputKey((k) => k + 1);
        },
        onError: (err) => {
          const tooBigOrType = err instanceof ApiError && err.status === 400;
          toast('danger', tooBigOrType ? 'শুধু JPG/PNG/WEBP ছবি বা PDF, সর্বোচ্চ ৫ MB' : 'আপলোড ব্যর্থ হয়েছে');
        },
      },
    );
  };
  return (
    <form onSubmit={submit} className="flex flex-wrap items-end gap-3 rounded-lg border border-navy/10 bg-white p-4">
      <FormField label="ধরন">
        <Select value={kind} onChange={(e) => setKind(e.target.value as DocumentKind)}>
          {Object.entries(KIND_LABEL).map(([k, label]) => (
            <option key={k} value={k}>
              {label}
            </option>
          ))}
        </Select>
      </FormField>
      <FormField label="নোট">
        <TextInput value={note} onChange={(e) => setNote(e.target.value)} />
      </FormField>
      <input
        key={inputKey}
        type="file"
        accept="image/jpeg,image/png,image/webp,application/pdf"
        aria-label="ফাইল"
        onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        className="text-sm"
      />
      <Button type="submit" disabled={!file} isLoading={upload.isPending}>
        আপলোড
      </Button>
    </form>
  );
}
