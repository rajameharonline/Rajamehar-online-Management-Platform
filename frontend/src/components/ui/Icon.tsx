/** Minimal inline-SVG icon set; avoids pulling an icon library for a handful of glyphs. */
const PATHS: Record<string, string> = {
  search: 'M11 19a8 8 0 1 1 0-16 8 8 0 0 1 0 16Zm10 2-5.5-5.5',
  plus: 'M12 5v14M5 12h14',
  check: 'M5 13l4 4L19 7',
  x: 'M6 6l12 12M18 6 6 18',
  chevronDown: 'M6 9l6 6 6-6',
  logout: 'M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4m7 14 5-5-5-5m5 5H9',
  bell: 'M6 8a6 6 0 1 1 12 0c0 7 3 9 3 9H3s3-2 3-9',
  menu: 'M4 6h16M4 12h16M4 18h16',
  filter: 'M4 5h16l-6 8v5l-4 2v-7L4 5Z',
  home: 'M3 11l9-8 9 8M5 9v11h14V9',
  user: 'M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-7 9a7 7 0 1 1 14 0',
  link: 'M9 15l6-6M8 10l-2.5 2.5a3.5 3.5 0 1 0 5 5L13 15M11 9l2.5-2.5a3.5 3.5 0 1 1 5 5L16 14',
  fileText: 'M7 3h8l4 4v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Zm8 0v4h4M9 13h6M9 17h6',
  card: 'M3 7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7Zm0 4h18',
  tag: 'M20 10 13 3H4v9l9 9 7-7a2 2 0 0 0 0-4ZM7 7h.01',
  userPlus: 'M10 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8Zm-6 9a6 6 0 0 1 12 0M18 8v6M15 11h6',
  package: 'M21 8 12 3 3 8l9 5 9-5ZM3 8v9l9 5 9-5V8M12 13v9',
  server: 'M4 4h16v6H4V4Zm0 10h16v6H4v-6Zm3 3h.01M7 7h.01',
  key: 'M15 7a3 3 0 1 1-3 3M3 21l6.5-6.5M9 15l-2-2',
  alert: 'M12 3 2 20h20L12 3Zm0 6v5m0 3h.01',
  signal: 'M4 20v-3M9 20v-7M14 20V9M19 20V5',
  zap: 'M13 2 4 14h7l-1 8 9-12h-7l1-8Z',
  wallet: 'M3 7a2 2 0 0 1 2-2h13v4M3 7v10a2 2 0 0 0 2 2h15V9H5a2 2 0 0 1-2-2Zm14 7h.01',
  coins: 'M12 3c4.4 0 8 1.3 8 3s-3.6 3-8 3-8-1.3-8-3 3.6-3 8-3Zm-8 3v6c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6',
  pie: 'M21 12A9 9 0 1 1 12 3v9h9Zm-6-9.5A9 9 0 0 1 21.5 9H15V2.5Z',
  activity: 'M3 12h4l3-8 4 16 3-8h4',
  tool: 'M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4 2.5-2.5Z',
  chart: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
  mail: 'M3 6h18v12H3V6Zm0 0 9 7 9-7',
  mapPin: 'M12 21s-7-6.2-7-12a7 7 0 1 1 14 0c0 5.8-7 12-7 12Zm0-9a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z',
  shield: 'M12 2 4 5v6c0 5 3.5 8.5 8 9 4.5-.5 8-4 8-9V5l-8-3Z',
};

export type IconName = keyof typeof PATHS;

export default function Icon({ name, size = 18, label }: { name: IconName; size?: number; label?: string }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={2}
      strokeLinecap="round"
      strokeLinejoin="round"
      role={label ? 'img' : 'presentation'}
      aria-label={label}
    >
      <path d={PATHS[name]} />
    </svg>
  );
}
