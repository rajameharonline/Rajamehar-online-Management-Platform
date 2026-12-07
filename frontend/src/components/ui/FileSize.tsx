/** Human-readable file size (KB/MB), tabular figures. */
export default function FileSize({ bytes }: { bytes: number }) {
  const text =
    bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  return <span className="tabular-nums">{text}</span>;
}
