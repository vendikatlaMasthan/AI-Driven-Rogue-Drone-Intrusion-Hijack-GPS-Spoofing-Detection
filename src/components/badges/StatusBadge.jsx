const STYLES = {
  New: 'border-red-500/35 bg-red-500/10 text-red-300',
  Acknowledged: 'border-blue-500/35 bg-blue-500/15 text-blue-300',
  Resolved: 'border-green-500/35 bg-green-500/15 text-green-300',
};

export function StatusBadge({ status }) {
  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${
        STYLES[status] || 'border-slate-600 bg-slate-800 text-slate-300'
      }`}
    >
      {status}
    </span>
  );
}
