const ACCENTS = {
  cyan: {
    bar: 'bg-cyan-400',
    iconBox: 'border-cyan-500/35 bg-cyan-500/10 text-cyan-300',
    value: 'text-white',
    glow: 'hover:shadow-glow-cyan hover:border-cyan-500/40',
  },
  blue: {
    bar: 'bg-blue-400',
    iconBox: 'border-blue-500/35 bg-blue-500/10 text-blue-300',
    value: 'text-white',
    glow: 'hover:shadow-glow-blue hover:border-blue-500/40',
  },
  green: {
    bar: 'bg-green-400',
    iconBox: 'border-green-500/35 bg-green-500/10 text-green-300',
    value: 'text-green-300',
    glow: 'hover:shadow-glow-green hover:border-green-500/40',
  },
  orange: {
    bar: 'bg-orange-400',
    iconBox: 'border-orange-500/35 bg-orange-500/10 text-orange-300',
    value: 'text-orange-300',
    glow: 'hover:shadow-glow-orange hover:border-orange-500/40',
  },
  red: {
    bar: 'bg-red-500',
    iconBox: 'border-red-500/40 bg-red-500/10 text-red-300',
    value: 'text-red-300',
    glow: 'hover:shadow-glow-red hover:border-red-500/45',
  },
  slate: {
    bar: 'bg-slate-400',
    iconBox: 'border-slate-600/40 bg-slate-700/30 text-slate-300',
    value: 'text-slate-200',
    glow: 'hover:border-slate-500/50',
  },
};

export function StatCard({ title, value, subtitle, icon: Icon, accent = 'cyan', extra }) {
  const theme = ACCENTS[accent] || ACCENTS.cyan;

  return (
    <div className={`soc-card animate-fade-in overflow-hidden p-4 ${theme.glow}`}>
      <div className={`absolute inset-x-0 top-0 h-[2px] opacity-60 ${theme.bar}`} aria-hidden="true" />
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.14em] text-slate-400">
            {title}
          </p>
          <p className={`mt-2 font-mono text-2xl font-bold tabular-nums tracking-tight ${theme.value}`}>
            {value}
          </p>
          {subtitle && <p className="mt-1 text-[11px] text-slate-400">{subtitle}</p>}
        </div>
        {Icon && (
          <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border ${theme.iconBox}`}>
            <Icon className="h-[18px] w-[18px]" aria-hidden="true" />
          </div>
        )}
      </div>
      {extra && <div className="mt-3 border-t border-soc-border pt-2.5">{extra}</div>}
    </div>
  );
}
