import { ResponsiveContainer, BarChart, Bar, Cell, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';

const SEV_COLORS = {
  Critical: '#EF4444',
  High: '#F97316',
  Medium: '#F59E0B',
  Low: '#22D3EE',
};

function SeverityTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-lg border border-soc-border-bright bg-soc-panel/95 px-3 py-2 text-xs shadow-xl">
      <p className="font-medium text-white">{item.name} Severity</p>
      <p className="mt-0.5 font-mono text-cyan-300">{item.count} alerts</p>
    </div>
  );
}

export function SeverityBreakdownChart({ data, height = 240 }) {
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 6, right: 20, left: 6, bottom: 4 }}>
          <CartesianGrid stroke="#1A2942" strokeDasharray="3 3" horizontal={false} />
          <XAxis
            type="number"
            stroke="#64748B"
            tick={{ fontSize: 11, fill: '#94A3B8' }}
            tickLine={false}
            axisLine={false}
            allowDecimals={false}
          />
          <YAxis
            type="category"
            dataKey="name"
            stroke="#64748B"
            tick={{ fontSize: 11, fill: '#CBD5E1' }}
            tickLine={false}
            axisLine={false}
            width={62}
          />
          <Tooltip content={<SeverityTooltip />} cursor={{ fill: 'rgba(34, 211, 238, 0.05)' }} />
          <Bar dataKey="count" radius={[0, 6, 6, 0]} maxBarSize={24}>
            {data.map((entry) => (
              <Cell key={entry.name} fill={SEV_COLORS[entry.name] || '#3B82F6'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
