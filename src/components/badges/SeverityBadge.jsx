const STYLES = {
  Critical: 'border-red-500/40 bg-red-500/15 text-red-300',
  High: 'border-orange-500/40 bg-orange-500/15 text-orange-300',
  Medium: 'border-amber-400/35 bg-amber-400/10 text-amber-200',
  Low: 'border-cyan-400/35 bg-cyan-400/10 text-cyan-200',
};

const DOTS = {
  Critical: 'bg-red-400',
  High: 'bg-orange-400',
  Medium: 'bg-amber-300',
  Low: 'bg-cyan-300',
};

export function SeverityBadge({ severity }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-wide ${
        STYLES[severity] || 'border-slate-600 bg-slate-800 text-slate-300'
      }`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${DOTS[severity] || 'bg-slate-400'}`} />
      {severity}
    </span>
  );
}
