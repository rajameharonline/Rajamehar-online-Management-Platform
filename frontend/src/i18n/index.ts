// Minimal i18n lookup; all UI text lives here, not in components.
const bn: Record<string, string> = { 'app.title': 'রাজমেহার অনলাইন' };

export const t = (key: string): string => bn[key] ?? key;
