interface Props {
  items: { value: string; label: string }[];
  value: string;
  onChange: (value: string) => void;
}

/** PRD §12.7: horizontal scroll on narrow screens, all tabs visible at lg+ (no wrapping either way). */
export default function Tabs({ items, value, onChange }: Props) {
  return (
    <div className="mb-4 flex gap-1 overflow-x-auto border-b border-navy/10">
      {items.map((item) => (
        <button
          key={item.value}
          onClick={() => onChange(item.value)}
          className={`shrink-0 px-3 py-2 text-sm font-medium ${
            item.value === value ? 'border-b-2 border-primary text-primary' : 'text-navy/50 hover:text-navy'
          }`}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
