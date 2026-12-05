/** Stacked daily columns: download + upload (one axis, bytes). Dataviz rules: palette validated
 * (CVD/contrast pass), <=24px bars, 4px rounded top, 2px surface gap between segments, hairline
 * grid, legend for the 2 series, per-column hover tooltip; the caller offers a table view. */
import { useState } from 'react';

import { formatBytes } from '../ui/format';

export const USAGE_COLORS = { download: '#1A73A8', upload: '#C46A12' } as const;

export interface UsageBar {
  label: string; // x label, e.g. "৫"
  title: string; // tooltip heading, e.g. "৫ ডিসেম্বর"
  download: number;
  upload: number;
}

const H = 180;
const PAD = { top: 8, right: 8, bottom: 22, left: 56 };
const GAP = 2;

function niceMax(v: number): number {
  if (v <= 0) return 1024 ** 3;
  const unit = 1024 ** Math.max(0, Math.floor(Math.log(v) / Math.log(1024)));
  const steps = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000];
  const n = v / unit;
  return (steps.find((s) => s >= n) ?? 1000) * unit;
}

function topRounded(x: number, y: number, w: number, h: number, r: number): string {
  const rr = Math.min(r, h, w / 2);
  return `M${x},${y + h} V${y + rr} Q${x},${y} ${x + rr},${y} H${x + w - rr} Q${x + w},${y} ${x + w},${y + rr} V${y + h} Z`;
}

export default function UsageBars({ bars, width = 720 }: { bars: UsageBar[]; width?: number }) {
  const [hover, setHover] = useState<number | null>(null);
  const plotW = width - PAD.left - PAD.right;
  const plotH = H - PAD.top - PAD.bottom;
  const max = niceMax(Math.max(0, ...bars.map((b) => b.download + b.upload)));
  const slot = plotW / Math.max(bars.length, 1);
  const bw = Math.min(24, slot * 0.7);
  const y = (v: number) => (v / max) * plotH;
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((f) => f * max);
  const every = Math.ceil(bars.length / 10);
  const hb = hover === null ? null : bars[hover];

  return (
    <div className="relative">
      <div className="mb-2 flex gap-4 text-xs text-navy/70">
        {(['download', 'upload'] as const).map((k) => (
          <span key={k} className="flex items-center gap-1.5">
            <span className="inline-block h-2.5 w-2.5 rounded-sm" style={{ background: USAGE_COLORS[k] }} />
            {k === 'download' ? 'ডাউনলোড' : 'আপলোড'}
          </span>
        ))}
      </div>
      <svg viewBox={`0 0 ${width} ${H}`} className="w-full" role="img" aria-label="দৈনিক ডাটা ব্যবহার">
        {ticks.map((t) => (
          <g key={t}>
            <line x1={PAD.left} x2={width - PAD.right} y1={PAD.top + plotH - y(t)} y2={PAD.top + plotH - y(t)} stroke="#E8E6E1" strokeWidth={1} />
            <text x={PAD.left - 6} y={PAD.top + plotH - y(t) + 3} textAnchor="end" className="fill-navy/50 text-[10px]">
              {formatBytes(t)}
            </text>
          </g>
        ))}
        {bars.map((b, i) => {
          const x = PAD.left + i * slot + (slot - bw) / 2;
          const dh = y(b.download);
          const uh = y(b.upload);
          const base = PAD.top + plotH;
          const upTop = base - dh - (dh && uh ? GAP : 0) - uh;
          return (
            <g key={i} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
              <rect x={PAD.left + i * slot} y={PAD.top} width={slot} height={plotH} fill="transparent" />
              {dh > 0 && (
                <path d={uh > 0 ? `M${x},${base} V${base - dh} H${x + bw} V${base} Z` : topRounded(x, base - dh, bw, dh, 4)} fill={USAGE_COLORS.download} opacity={hover === null || hover === i ? 1 : 0.5} />
              )}
              {uh > 0 && <path d={topRounded(x, upTop, bw, uh, 4)} fill={USAGE_COLORS.upload} opacity={hover === null || hover === i ? 1 : 0.5} />}
              {i % every === 0 && (
                <text x={x + bw / 2} y={H - 6} textAnchor="middle" className="fill-navy/50 text-[10px]">
                  {b.label}
                </text>
              )}
            </g>
          );
        })}
      </svg>
      {hb && hover !== null && (
        <div
          className="pointer-events-none absolute top-6 z-10 whitespace-nowrap rounded-md border border-navy/10 bg-white px-3 py-2 text-xs text-navy shadow"
          style={{ left: `${((PAD.left + hover * slot + slot / 2) / width) * 100}%`, transform: 'translateX(-50%)' }}
        >
          <p className="mb-1 font-semibold">{hb.title}</p>
          <p>ডাউনলোড: {formatBytes(hb.download)}</p>
          <p>আপলোড: {formatBytes(hb.upload)}</p>
        </div>
      )}
    </div>
  );
}
