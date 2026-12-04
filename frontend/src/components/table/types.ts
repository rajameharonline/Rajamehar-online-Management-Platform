import type { ReactNode } from 'react';

export interface Column<T> {
  key: string;
  label: string;
  align?: 'left' | 'right';
  sortable?: boolean;
  cell?: (row: T) => ReactNode;
}
