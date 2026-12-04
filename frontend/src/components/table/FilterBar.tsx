import type { ReactNode } from 'react';

import Button from '../ui/Button';
import Icon from '../ui/Icon';
import { TextInput } from '../ui/FormField';

interface Props {
  search: string;
  onSearchChange: (value: string) => void;
  onReset?: () => void;
  children?: ReactNode;
}

export default function FilterBar({ search, onSearchChange, onReset, children }: Props) {
  return (
    <div className="mb-3 flex flex-wrap items-center gap-2">
      <div className="relative">
        <span className="pointer-events-none absolute left-2.5 top-2.5 text-navy/40">
          <Icon name="search" size={16} />
        </span>
        <TextInput
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="খুঁজুন…"
          className="pl-8"
        />
      </div>
      {children}
      {onReset && (
        <Button variant="ghost" onClick={onReset}>
          রিসেট
        </Button>
      )}
    </div>
  );
}
