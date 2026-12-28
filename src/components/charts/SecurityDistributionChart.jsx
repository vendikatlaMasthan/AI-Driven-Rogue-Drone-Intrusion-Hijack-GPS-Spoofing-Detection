import { ResponsiveContainer, PieChart, Pie, Cell, Tooltip } from 'recharts';

function PieTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-lg border border-soc-border-bright bg-soc-panel/95 px-3 py-2 text-xs shadow-xl">
      <p className="font-medium text-white">{item.name}</p>
      <p className="mt-0.5 font-mono text-slate-300">{item.value} drones</p>
    </div>
  );
}

export function SecurityDistributionChart({ normalCount, suspiciousCount, height = 270 }) {
  const data = [
    { name: 'Normal', value: normalCount, color: '#22D3EE' },
    { name: 'Suspicious', value: suspiciousCount, color: '#EF4444' },
  ];
  const total = normalCount + suspiciousCount;

  return (
    <div className="flex h-full flex-col items-center justify-center">
      <div className="relative" style={{ width: '100%', height: height - 48 }}>
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius="60%"
              outerRadius="82%"
              paddingAngle={4}
              dataKey="value"
              stroke="none"
            >
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
              ))}
            </Pie>
            <Tooltip content={<PieTooltip />} />
          </PieChart>
        </ResponsiveContainer>
        <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
          <span className="font-mono text-2xl font-semibold text-white">{total}</span>
          <span className="text-[11px] uppercase tracking-wider text-slate-400">Tracked</span>
        </div>
      </div>
      <div className="mt-2 flex items-center gap-6 text-xs">
        {data.map((item) => (
          <div key={item.name} className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: item.color }} />
            <span className="text-slate-300">{item.name}</span>
            <span className="font-mono font-semibold text-white">{item.value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
