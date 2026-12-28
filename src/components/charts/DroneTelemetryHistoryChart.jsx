import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';

function HistTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null;
  return (
    <div className="rounded-lg border border-soc-border-bright bg-soc-panel/95 px-3 py-2 text-xs shadow-xl">
      <p className="mb-1 font-mono text-slate-300">{label}</p>
      {payload.map((entry) => (
        <div key={entry.dataKey} className="flex items-center justify-between gap-4">
          <span className="text-slate-400">{entry.name}</span>
          <span className="font-mono font-semibold text-white">
            {entry.value} {entry.dataKey === 'altitude' ? 'm' : 'm/s'}
          </span>
        </div>
      ))}
    </div>
  );
}

export function DroneTelemetryHistoryChart({ data = [], height = 220 }) {
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 12, left: -16, bottom: 0 }}>
          <defs>
            <linearGradient id="altGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.32} />
              <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="spdGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#22D3EE" stopOpacity={0.28} />
              <stop offset="95%" stopColor="#22D3EE" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#1A2942" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="time"
            stroke="#64748B"
            tick={{ fontSize: 10, fill: '#94A3B8' }}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            yAxisId="alt"
            stroke="#64748B"
            tick={{ fontSize: 10, fill: '#94A3B8' }}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            yAxisId="spd"
            orientation="right"
            stroke="#64748B"
            tick={{ fontSize: 10, fill: '#64748B' }}
            tickLine={false}
            axisLine={false}
            hide
          />
          <Tooltip content={<HistTooltip />} />
          <Area
            yAxisId="alt"
            type="monotone"
            dataKey="altitude"
            name="Altitude"
            stroke="#3B82F6"
            strokeWidth={2}
            fill="url(#altGrad)"
          />
          <Area
            yAxisId="spd"
            type="monotone"
            dataKey="speed"
            name="Speed"
            stroke="#22D3EE"
            strokeWidth={2}
            fill="url(#spdGrad)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
