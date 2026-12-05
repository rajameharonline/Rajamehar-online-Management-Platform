import { useRoles } from './useStaff';
import type { Role } from '../../types';

interface Props {
  value: Role[];
  onChange: (roles: Role[]) => void;
}

export default function RoleCheckboxes({ value, onChange }: Props) {
  const { data: roles } = useRoles();
  const toggle = (name: Role) =>
    onChange(value.includes(name) ? value.filter((r) => r !== name) : [...value, name]);

  return (
    <div className="flex flex-wrap gap-3">
      {roles?.map((r) => (
        <label key={r.id} className="flex items-center gap-1.5 text-sm">
          <input type="checkbox" checked={value.includes(r.name)} onChange={() => toggle(r.name)} />
          {r.name}
        </label>
      ))}
    </div>
  );
}
