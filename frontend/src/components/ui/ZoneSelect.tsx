import { useZones } from '../../hooks/useZones';
import { Select } from './FormField';

interface Props {
  value: number | null;
  onChange: (id: number | null) => void;
  emptyLabel?: string;
  /** hide this zone and everything under it (a zone can't be its own parent) */
  excludeId?: number;
}

export default function ZoneSelect({ value, onChange, emptyLabel = 'কোনোটি নয়', excludeId }: Props) {
  const { nodes } = useZones();
  const hidden = new Set<number>();
  if (excludeId) {
    hidden.add(excludeId);
    nodes.forEach((n) => n.parent !== null && hidden.has(n.parent) && hidden.add(n.id));
  }
  return (
    <Select value={value ?? ''} onChange={(e) => onChange(e.target.value ? Number(e.target.value) : null)}>
      <option value="">{emptyLabel}</option>
      {nodes
        .filter((n) => !hidden.has(n.id))
        .map((n) => (
          <option key={n.id} value={n.id}>
            {n.path}
          </option>
        ))}
    </Select>
  );
}
