import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';

const BAR_COLORS = ['#EF4444', '#F97316', '#F59E0B', '#3B82F6', '#22D3EE', '#8B5CF6'];

function BarTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-lg border border-soc-border-bright bg-soc-panel/95 px-3 py-2 text-xs shadow-xl">
      <p className="font-medium text-white">{item.fullName}</p>
      <p className="mt-0.5 font-mono text-cyan-300">
        {item.count} alert{item.count === 1 ? '' : 's'}
      </p>
    </div>
  );
}

export function AlertsByTypeChart({ data, height = 270 }) {
  return (
    <div style={{ width: '100%', height }}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 12, left: -18, bottom: 20 }}>
          <CartesianGrid stroke="#1E2D45" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="name"
            stroke="#64748B"
            tick={{ fontSize: 10, fill: '#94A3B8' }}
            tickLine={false}
            axisLine={false}
            interval={0}
            angle={-15}
            textAnchor="end"
            height={48}
          />
          <YAxis
            stroke="#64748B"
            tick={{ fontSize: 11, fill: '#94A3B8' }}
            tickLine={false}
            axisLine={false}
            allowDecimals={false}
          />
          <Tooltip content={<BarTooltip />} cursor={{ fill: 'rgba(34, 211, 238, 0.06)' }} />
          <Bar dataKey="count" radius={[6, 6, 0, 0]} maxBarSize={48}>
            {data.map((entry, idx) => (
              <Cell key={entry.fullName} fill={BAR_COLORS[idx % BAR_COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
