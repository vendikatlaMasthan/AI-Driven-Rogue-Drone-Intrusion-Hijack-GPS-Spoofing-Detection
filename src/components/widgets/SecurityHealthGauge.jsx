import { ShieldCheck, ShieldAlert, AlertTriangle } from 'lucide-react';

const TONE_MAP = {
  green: {
    stroke: '#22C55E',
    text: 'text-green-300',
    badge: 'border-green-500/40 bg-green-500/15 text-green-300',
    Icon: ShieldCheck,
  },
  cyan: {
    stroke: '#22D3EE',
    text: 'text-cyan-300',
    badge: 'border-cyan-500/40 bg-cyan-500/15 text-cyan-200',
    Icon: ShieldCheck,
  },
  orange: {
    stroke: '#F59E0B',
    text: 'text-orange-300',
    badge: 'border-orange-500/40 bg-orange-500/15 text-orange-300',
    Icon: AlertTriangle,
  },
  red: {
    stroke: '#EF4444',
    text: 'text-red-300',
    badge: 'border-red-500/45 bg-red-500/15 text-red-300',
    Icon: ShieldAlert,
  },
};

export function SecurityHealthGauge({ score, threatLevel }) {
  const tone = TONE_MAP[threatLevel?.tone] || TONE_MAP.cyan;
  const Icon = tone.Icon;
  const radius = 56;
  const circumference = 2 * Math.PI * radius;
  const arcFraction = 0.75; // 270-degree command arc
  const maxDash = circumference * arcFraction;
  const progressDash = maxDash * (Math.max(0, Math.min(100, score)) / 100);

  return (
    <div className="flex flex-col items-center">
      <div className="relative h-[148px] w-[148px]">
        <svg viewBox="0 0 140 140" className="h-full w-full -rotate-[225deg]">
          {/* Subtle Outer Tick Ring */}
          <circle
            cx="70"
            cy="70"
            r="64"
            fill="none"
            stroke="#1A2942"
            strokeWidth="1"
            strokeDasharray="2 6"
          />
          {/* Background Track */}
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke="#13213B"
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={`${maxDash} ${circumference}`}
          />
          {/* Active Score Arc */}
          <circle
            cx="70"
            cy="70"
            r={radius}
            fill="none"
            stroke={tone.stroke}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={`${progressDash} ${circumference}`}
            style={{
              transition: 'stroke-dasharray 500ms ease, stroke 300ms ease',
              filter: `drop-shadow(0 0 6px ${tone.stroke}66)`,
            }}
          />
        </svg>

        <div className="absolute inset-0 flex flex-col items-center justify-center pt-1">
          <span className="font-mono text-[10px] uppercase tracking-[0.18em] text-slate-400">
            Integrity
          </span>
          <span className={`font-mono text-3xl font-bold tracking-tight ${tone.text}`}>
            {score}
          </span>
          <span className="font-mono text-[10px] text-slate-500">/ 100</span>
        </div>
      </div>

      <span
        className={`-mt-2 inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-[11px] font-semibold tracking-wider ${tone.badge}`}
      >
        <Icon className="h-3.5 w-3.5" aria-hidden="true" />
        {threatLevel?.code} · {threatLevel?.label}
      </span>
    </div>
  );
}
