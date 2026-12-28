import { CheckCircle2, AlertTriangle, Info, ShieldAlert, X } from 'lucide-react';
import { useDroneSOC } from '../../context/DroneSOCContext';

const TONES = {
  green: {
    container: 'border-green-500/40 bg-soc-panel/95 shadow-glow-green',
    icon: CheckCircle2,
    iconColor: 'text-green-400',
  },
  red: {
    container: 'border-red-500/45 bg-soc-panel/95 shadow-glow-red',
    icon: ShieldAlert,
    iconColor: 'text-red-400',
  },
  orange: {
    container: 'border-orange-500/40 bg-soc-panel/95 shadow-glow-orange',
    icon: AlertTriangle,
    iconColor: 'text-orange-400',
  },
  cyan: {
    container: 'border-cyan-500/40 bg-soc-panel/95 shadow-glow-cyan',
    icon: Info,
    iconColor: 'text-cyan-400',
  },
  info: {
    container: 'border-blue-500/40 bg-soc-panel/95',
    icon: Info,
    iconColor: 'text-blue-400',
  },
};

export function ToastContainer() {
  const { toasts, dismissToast } = useDroneSOC();

  if (toasts.length === 0) return null;

  return (
    <div
      className="pointer-events-none fixed bottom-4 right-4 z-[9999] flex w-full max-w-sm flex-col gap-2 px-4 sm:px-0"
      aria-live="polite"
      aria-atomic="false"
    >
      {toasts.map((toast) => {
        const theme = TONES[toast.tone] || TONES.info;
        const Icon = theme.icon;

        return (
          <div
            key={toast.id}
            role="status"
            className={`pointer-events-auto animate-slide-in flex items-start gap-3 rounded-xl border p-3.5 backdrop-blur-md ${theme.container}`}
          >
            <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${theme.iconColor}`} aria-hidden="true" />
            <div className="min-w-0 flex-1">
              {toast.title && (
                <p className="text-xs font-semibold text-white">{toast.title}</p>
              )}
              <p className="text-xs leading-relaxed text-slate-300">{toast.message}</p>
            </div>
            <button
              type="button"
              onClick={() => dismissToast(toast.id)}
              className="rounded p-0.5 text-slate-400 transition-colors hover:bg-soc-elevated hover:text-white"
              aria-label="Dismiss notification"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>
        );
      })}
    </div>
  );
}
