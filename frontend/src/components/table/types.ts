import type { ReactNode } from 'react';

export interface Column<T> {
  key: string;
  label: string;
  align?: 'left' | 'right';
  sortable?: boolean;
  cell?: (row: T) => ReactNode;
  /** PRD §12.7: 1 always shown, 2 from md, 3 from lg; mobile card view shows only 1 and 2. Default 1. */
  priority?: 1 | 2 | 3;
}
