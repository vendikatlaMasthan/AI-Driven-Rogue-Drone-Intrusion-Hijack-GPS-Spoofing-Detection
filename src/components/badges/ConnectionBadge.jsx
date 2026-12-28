import { Wifi, WifiOff, SignalLow } from 'lucide-react';

const CONFIG = {
  online: {
    label: 'Online',
    className: 'border-green-500/30 bg-green-500/10 text-green-300',
    Icon: Wifi,
  },
  weak: {
    label: 'Weak',
    className: 'border-orange-500/35 bg-orange-500/10 text-orange-300',
    Icon: SignalLow,
  },
  lost: {
    label: 'Lost',
    className: 'border-slate-500/40 bg-slate-700/40 text-slate-300',
    Icon: WifiOff,
  },
};

export function ConnectionBadge({ connection }) {
  const { label, className, Icon } = CONFIG[connection] || CONFIG.lost;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium ${className}`}
    >
      <Icon className="h-3 w-3" aria-hidden="true" />
      {label}
    </span>
  );
}
