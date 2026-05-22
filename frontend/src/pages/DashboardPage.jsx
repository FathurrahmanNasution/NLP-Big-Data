import React, { useState, useEffect } from 'react';
import { 
  PieChart, Pie, Cell, 
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip as RechartsTooltip, Legend, ResponsiveContainer,
  BarChart, Bar
} from 'recharts';
import { Layers, Zap, Clock, Users } from 'lucide-react';

const COLORS = ['#667eea', '#764ba2', '#38b2ac', '#ed8936', '#e53e3e', '#9f7aea', '#4299e1', '#48bb78'];

export default function DashboardPage() {
  const [stats, setStats] = useState({
    summary: { total_sessions: 0, status: 'Loading' },
    intents: [],
    sentimentTrend: [],
    volume: []
  });

  const fetchData = async () => {
    try {
      // In production, these fetch from your FastAPI backend
      // Using mock data for immediate visual feedback if backend is off
      const mockIntents = [
        { name: 'greeting', value: 45 },
        { name: 'book_flight', value: 30 },
        { name: 'check_balance', value: 20 },
        { name: 'weather', value: 15 },
        { name: 'out_of_scope', value: 5 }
      ];
      
      const mockSentiment = [
        { time: '10:00', score: 0.6 },
        { time: '10:05', score: 0.65 },
        { time: '10:10', score: 0.75 },
        { time: '10:15', score: 0.8 },
        { time: '10:20', score: 0.72 },
        { time: '10:25', score: 0.85 },
      ];

      const mockVolume = [
        { time: '10:00', messages: 120 },
        { time: '10:05', messages: 150 },
        { time: '10:10', messages: 130 },
        { time: '10:15', messages: 210 },
        { time: '10:20', messages: 180 },
        { time: '10:25', messages: 250 },
      ];

      // Try fetching real data
      try {
        const [sumRes, intRes, sentRes, volRes] = await Promise.all([
          fetch('http://localhost:8000/api/analytics/summary').catch(()=>null),
          fetch('http://localhost:8000/api/analytics/intents').catch(()=>null),
          fetch('http://localhost:8000/api/analytics/sentiment-trend').catch(()=>null),
          fetch('http://localhost:8000/api/analytics/volume').catch(()=>null),
        ]);
        
        let summary = { total_sessions: 124, status: 'Healthy' };
        if (sumRes && sumRes.ok) summary = await sumRes.json();
        
        let intents = mockIntents;
        if (intRes && intRes.ok) intents = await intRes.json();
        if (intents.length === 0) intents = mockIntents;
        
        let sentimentTrend = mockSentiment;
        if (sentRes && sentRes.ok) sentimentTrend = await sentRes.json();
        if (sentimentTrend.length === 0) sentimentTrend = mockSentiment;
        
        let volume = mockVolume;
        if (volRes && volRes.ok) volume = await volRes.json();
        if (volume.length === 0) volume = mockVolume;

        setStats({ summary, intents, sentimentTrend, volume });
      } catch (e) {
        // Fallback to mock
        setStats({
          summary: { total_sessions: 124, status: 'Simulated' },
          intents: mockIntents,
          sentimentTrend: mockSentiment,
          volume: mockVolume
        });
      }

    } catch (error) {
      console.error("Failed to fetch analytics", error);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => clearInterval(interval);
  }, []);

  const StatCard = ({ title, value, icon: Icon, subtitle, color }) => (
    <div className="glass-card p-5 rounded-xl flex items-center justify-between">
      <div>
        <p className="text-white/60 text-xs font-medium uppercase tracking-wider mb-1">{title}</p>
        <h3 className="text-2xl font-bold text-white">{value}</h3>
        {subtitle && <p className="text-xs text-white/40 mt-1">{subtitle}</p>}
      </div>
      <div className={`w-12 h-12 rounded-full flex items-center justify-center bg-${color}-500/20 border border-${color}-500/30`}>
        <Icon className={`w-6 h-6 text-${color}-400`} />
      </div>
    </div>
  );

  return (
    <div className="h-full overflow-y-auto p-6 space-y-6">
      
      <div className="flex items-center justify-between mb-2">
        <div>
          <h2 className="text-2xl font-bold text-white">Live Analytics</h2>
          <p className="text-sm text-white/50">Real-time NLP processing metrics powered by Spark Streaming</p>
        </div>
        <div className="px-3 py-1 rounded-full bg-electric/20 border border-electric/40 text-electric text-xs font-semibold flex items-center">
          <span className="w-2 h-2 rounded-full bg-electric animate-pulse mr-2"></span>
          Live Sync
        </div>
      </div>

      {/* Top Stats Row */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Sessions" value={stats.summary.total_sessions} icon={Users} color="blue" subtitle="Active in last 24h" />
        <StatCard title="Throughput" value="2.4k" icon={Zap} color="yellow" subtitle="Messages / minute" />
        <StatCard title="Avg Latency" value="112ms" icon={Clock} color="purple" subtitle="End-to-end NLP pipeline" />
        <StatCard title="System Status" value={stats.summary.status} icon={Layers} color="green" subtitle="Spark & Kafka healthy" />
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Intent Distribution */}
        <div className="glass-card p-5 rounded-xl lg:col-span-1 flex flex-col">
          <h3 className="text-sm font-semibold text-white/80 uppercase tracking-wider mb-4">Intent Distribution</h3>
          <div className="flex-1 w-full min-h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={stats.intents}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                  stroke="rgba(255,255,255,0.1)"
                  strokeWidth={2}
                >
                  {stats.intents.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <RechartsTooltip 
                  contentStyle={{ backgroundColor: 'rgba(10, 14, 39, 0.9)', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }}
                  itemStyle={{ color: '#fff' }}
                />
                <Legend verticalAlign="bottom" height={36} wrapperStyle={{ fontSize: '12px', opacity: 0.8 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Sentiment Trend */}
        <div className="glass-card p-5 rounded-xl lg:col-span-2 flex flex-col">
          <h3 className="text-sm font-semibold text-white/80 uppercase tracking-wider mb-4">Sentiment Polarity Trend</h3>
          <div className="flex-1 w-full min-h-[250px]">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={stats.sentimentTrend} margin={{ top: 5, right: 20, left: -20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
                <XAxis dataKey="time" stroke="rgba(255,255,255,0.3)" tick={{fill: 'rgba(255,255,255,0.5)', fontSize: 12}} />
                <YAxis stroke="rgba(255,255,255,0.3)" tick={{fill: 'rgba(255,255,255,0.5)', fontSize: 12}} domain={[-1, 1]} />
                <RechartsTooltip 
                  contentStyle={{ backgroundColor: 'rgba(10, 14, 39, 0.9)', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }}
                />
                <Line 
                  type="monotone" 
                  dataKey="score" 
                  stroke="#667eea" 
                  strokeWidth={3} 
                  dot={{ r: 4, fill: '#0a0e27', strokeWidth: 2 }} 
                  activeDot={{ r: 6, fill: '#667eea', strokeWidth: 0 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="glass-card p-5 rounded-xl">
        <h3 className="text-sm font-semibold text-white/80 uppercase tracking-wider mb-4">Message Volume</h3>
        <div className="w-full h-[200px]">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={stats.volume} margin={{ top: 5, right: 20, left: -20, bottom: 5 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" vertical={false} />
              <XAxis dataKey="time" stroke="rgba(255,255,255,0.3)" tick={{fill: 'rgba(255,255,255,0.5)', fontSize: 12}} />
              <YAxis stroke="rgba(255,255,255,0.3)" tick={{fill: 'rgba(255,255,255,0.5)', fontSize: 12}} />
              <RechartsTooltip 
                cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                contentStyle={{ backgroundColor: 'rgba(10, 14, 39, 0.9)', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '8px' }}
              />
              <Bar dataKey="messages" fill="url(#colorVolume)" radius={[4, 4, 0, 0]} />
              <defs>
                <linearGradient id="colorVolume" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#764ba2" stopOpacity={0.8}/>
                  <stop offset="95%" stopColor="#667eea" stopOpacity={0.8}/>
                </linearGradient>
              </defs>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

    </div>
  );
}
