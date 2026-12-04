/** Brand tokens: PRD §12.5.1 (single palette for every page). Status colors live only in
 * StatusBadge/StatusCell — never used ad hoc elsewhere. */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: { DEFAULT: '#08648A', 500: '#4D8DB9', 200: '#96D6FF' },
        surface: { page: '#FEF9F2', DEFAULT: '#FFFFFF', muted: '#F3F1EC' },
        cream: '#FEEFC6',
        accent: '#D78326',
        success: { DEFAULT: '#4B953D', text: '#19614B' },
        warning: '#F5B52F',
        danger: '#D6361E',
        muted: { DEFAULT: '#87A281', light: '#B8CEB4' },
        blush: '#F6E3E8',
        navy: '#0A0F1F',
        chart: { 1: '#08648A', 2: '#D78326', 3: '#4B953D', 4: '#825D98', 5: '#82436E', 6: '#87A281' },
      },
      fontFamily: { sans: ['"Noto Sans Bengali"', 'ui-sans-serif', 'system-ui'] },
    },
  },
};
