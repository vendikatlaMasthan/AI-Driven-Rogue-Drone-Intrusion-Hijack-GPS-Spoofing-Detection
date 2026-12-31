import { useEffect, useState } from 'react';
import { LineChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from 'recharts';
import { api } from '../../services/api';

export function GPSIntegrity({ id, replay }) {
  const [livePoints, setPoints] = useState([]);
  const points = replay || livePoints;
  useEffect(() => {
    if (replay) return;
    let active = true;
    let timer;
    async function update() {
      try {
        const data = await api.get('/api/gps/' + encodeURIComponent(id) + '/residuals');
        if (active) setPoints(data);
      } catch {
        if (active) setPoints(null);
      } finally {
        if (active) timer = setTimeout(update, 2000);
      }
    }
    update();
    return () => { active = false; clearTimeout(timer); };
  }, [id, replay]);
  return (
    <section className="soc-card p-5">
      <h3 className="font-semibold text-white">GPS integrity</h3>
      <p className="mb-4 text-xs text-slate-400">GPS position residual in metres · Last 100 samples</p>
      {points?.length ? (
        <ResponsiveContainer width="100%" height={210}>
          <LineChart data={points}>
            <XAxis dataKey="timestamp" tickFormatter={t => t.slice(11,19)} minTickGap={40} stroke="#94a3b8" />
            <YAxis width={48} stroke="#94a3b8" />
            <Tooltip contentStyle={{background:'#0f172a',borderColor:'#334155'}} />
            <Legend />
            <Line dataKey="residual" name="Residual (m)" dot={false} stroke="#22d3ee" isAnimationActive={false}/>
            <Line dataKey="threshold" name="Kalman limit (m)" dot={false} stroke="#fbbf24" strokeDasharray="6 4" isAnimationActive={false}/>
          </LineChart>
        </ResponsiveContainer>
      ) : <p className="text-sm text-slate-300">{points ? 'Waiting for consecutive registered fixes…' : 'Telemetry unavailable. Retrying…'}</p>}
    </section>
  );
}
