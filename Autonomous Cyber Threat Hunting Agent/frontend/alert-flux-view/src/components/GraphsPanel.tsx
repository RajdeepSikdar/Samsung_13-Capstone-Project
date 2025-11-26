import { useEffect, useMemo, useState } from 'react';
import { Alert } from '@/types/alert';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  Legend,
  CartesianGrid,
} from 'recharts';
import { Card } from '@/components/ui/card';

interface GraphsPanelProps {
  alerts?: Alert[];
  ws?: WebSocket | null;
}

const COLORS = {
  high: '#ef4444',
  medium: '#f59e0b',
  low: '#10b981',
  line: '#60a5fa',
  bar: '#7c3aed',
};

const bucketMinutes = 60; // last 60 minutes

export default function GraphsPanel({ alerts: initialAlerts = [], ws = null }: GraphsPanelProps) {
  const [alerts, setAlerts] = useState<Alert[]>(initialAlerts);

  // Merge prop updates
  useEffect(() => {
    setAlerts(initialAlerts);
  }, [initialAlerts]);

  // Listen to WebSocket updates if available
  useEffect(() => {
    if (!ws) return;
    const handler = (ev: MessageEvent) => {
      try {
        const data = JSON.parse(ev.data);
        if (data.type === 'initial-data') {
          setAlerts(data.alerts);
        } else if (data.type === 'alerts-update') {
          setAlerts((prev) => {
            const updated = [...data.alerts, ...prev];
            return updated.slice(0, 1000);
          });
        }
      } catch (e) {
        // ignore
      }
    };

    ws.addEventListener('message', handler);
    return () => ws.removeEventListener('message', handler);
  }, [ws]);

  // Time series: counts per minute for last bucketMinutes
  const timeSeries = useMemo(() => {
    const now = Date.now();
    const buckets: Record<string, number> = {};
    for (let i = bucketMinutes - 1; i >= 0; i--) {
      const t = new Date(now - i * 60000);
      const key = `${t.getHours().toString().padStart(2, '0')}:${t
        .getMinutes()
        .toString()
        .padStart(2, '0')}`;
      buckets[key] = 0;
    }

    alerts.forEach((a) => {
      const d = new Date(a.timestamp);
      const key = `${d.getHours().toString().padStart(2, '0')}:${d
        .getMinutes()
        .toString()
        .padStart(2, '0')}`;
      if (key in buckets) buckets[key] += 1;
    });

    return Object.entries(buckets).map(([time, count]) => ({ time, count }));
  }, [alerts]);

  const severityCounts = useMemo(() => {
    const res = { HIGH: 0, MEDIUM: 0, LOW: 0 };
    alerts.forEach((a) => {
      if (a.confidence > 0.95) res.HIGH++;
      else if (a.confidence >= 0.8) res.MEDIUM++;
      else res.LOW++;
    });
    return [
      { name: 'HIGH', value: res.HIGH },
      { name: 'MEDIUM', value: res.MEDIUM },
      { name: 'LOW', value: res.LOW },
    ];
  }, [alerts]);

  const topTypes = useMemo(() => {
    const map = new Map<string, number>();
    alerts.forEach((a) => map.set(a.type, (map.get(a.type) || 0) + 1));
    return Array.from(map.entries())
      .sort((a, b) => b[1] - a[1])
      .slice(0, 8)
      .map(([name, value]) => ({ name, value }));
  }, [alerts]);

  const topSources = useMemo(() => {
    const map = new Map<string, number>();
    alerts.forEach((a) => map.set(a.source, (map.get(a.source) || 0) + 1));
    return Array.from(map.entries()).map(([name, value]) => ({ name, value }));
  }, [alerts]);

  return (
    <div className="space-y-4 mt-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="md:col-span-2 p-4">
          <h3 className="font-mono font-bold mb-2">Alerts Over Time (last {bucketMinutes} minutes)</h3>
          <div style={{ width: '100%', height: 220 }}>
            <ResponsiveContainer>
              <LineChart data={timeSeries}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="time" tick={{ fontSize: 11 }} interval={Math.max(0, Math.floor(bucketMinutes / 8) - 1)} />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Line type="monotone" dataKey="count" stroke={COLORS.line} strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-4">
          <h3 className="font-mono font-bold mb-2">Severity Distribution</h3>
          <div style={{ width: '100%', height: 200 }}>
            <ResponsiveContainer>
              <PieChart>
                <Pie data={severityCounts} dataKey="value" nameKey="name" innerRadius={40} outerRadius={70} label>
                  <Cell key="high" fill={COLORS.high} />
                  <Cell key="medium" fill={COLORS.medium} />
                  <Cell key="low" fill={COLORS.low} />
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className="p-4 md:col-span-2">
          <h3 className="font-mono font-bold mb-2">Top Alert Types</h3>
          <div style={{ width: '100%', height: 220 }}>
            <ResponsiveContainer>
              <BarChart data={topTypes} layout="vertical">
                <XAxis type="number" />
                <YAxis type="category" dataKey="name" width={180} />
                <Tooltip />
                <Bar dataKey="value" fill={COLORS.bar} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-4">
          <h3 className="font-mono font-bold mb-2">By Source</h3>
          <div style={{ width: '100%', height: 220 }}>
            <ResponsiveContainer>
              <BarChart data={topSources} layout="vertical">
                <XAxis type="number" />
                <YAxis type="category" dataKey="name" width={120} />
                <Tooltip />
                <Bar dataKey="value" fill="#06b6d4" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
}
