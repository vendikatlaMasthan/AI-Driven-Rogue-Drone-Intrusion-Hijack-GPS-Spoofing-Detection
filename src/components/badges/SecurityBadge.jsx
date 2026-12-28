import { ShieldCheck, ShieldAlert } from 'lucide-react';

export function SecurityBadge({ security }) {
  const isSuspicious = security === 'suspicious';
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium ${
        isSuspicious
          ? 'border-red-500/40 bg-red-500/15 text-red-300'
          : 'border-cyan-500/30 bg-cyan-500/10 text-cyan-200'
      }`}
    >
      {isSuspicious ? (
        <ShieldAlert className="h-3 w-3" aria-hidden="true" />
      ) : (
        <ShieldCheck className="h-3 w-3" aria-hidden="true" />
      )}
      {isSuspicious ? 'Suspicious' : 'Normal'}
    </span>
  );
}
