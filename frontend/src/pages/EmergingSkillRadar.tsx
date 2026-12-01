import React, { useState, useEffect, useMemo } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';
import {
  TrendingUp,
  TrendingDown,
  Minus,
  Search,
  Filter,
  Info,
  ChevronDown,
  ChevronUp,
  Activity,
  Database,
  Sparkles,
} from 'lucide-react';
import api from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';

interface HistoricalPoint { period: string; demand_share_pct: number; posting_count: number; }
interface EmergingSkillItem {
  skill_id: number; skill_name: string; category: string;
  trend_direction: 'rising' | 'stable' | 'declining';
  annualised_growth_pct: number; current_demand_share: number;
  mean_demand_share_pct: number; total_posting_count: number;
  data_periods: number; confidence: 'High' | 'Medium' | 'Low';
  forecast_mae: number | null; forecast_next_3m: [number, number, number];
  historical_series: HistoricalPoint[];
}

function titleCase(str: string) { return str.split(' ').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' '); }
function trendBg(d: string) { return d === 'rising' ? 'bg-emerald-100 text-emerald-800 border-emerald-200' : d === 'stable' ? 'bg-indigo-100 text-indigo-800 border-indigo-200' : 'bg-rose-100 text-rose-800 border-rose-200'; }
function trendBorder(d: string) { return d === 'rising' ? 'border-emerald-200 hover:border-emerald-400' : d === 'stable' ? 'border-indigo-200 hover:border-indigo-400' : 'border-rose-200 hover:border-rose-400'; }
function trendLineColor(d: string) { return d === 'rising' ? '#10b981' : d === 'stable' ? '#6366f1' : '#f43f5e'; }
function confidenceBadge(c: string) { return c === 'High' ? 'bg-emerald-100 text-emerald-800' : c === 'Medium' ? 'bg-amber-100 text-amber-800' : 'bg-slate-100 text-slate-600'; }

function Sparkline({ data, trend }: { data: HistoricalPoint[]; trend: string }) {
  if (!data || data.length < 2) return null;
  return (
    <ResponsiveContainer width="100%" height={40}>
      <LineChart data={data} margin={{ top: 2, right: 2, bottom: 2, left: 2 }}>
        <Line type="monotone" dataKey="demand_share_pct" stroke={trendLineColor(trend)} strokeWidth={2} dot={false} isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

function DetailChart({ skill }: { skill: EmergingSkillItem }) {
  const forecast = skill.forecast_next_3m;
  const lastPoint = skill.historical_series[skill.historical_series.length - 1];
  const histData = skill.historical_series.map(p => ({ period: p.period, demand_share_pct: p.demand_share_pct, forecast: null as number | null }));
  if (lastPoint) histData[histData.length - 1] = { ...histData[histData.length - 1], forecast: lastPoint.demand_share_pct };
  const forecastData = forecast.map((val, i) => ({ period: `F+${i + 1}`, demand_share_pct: null as number | null, forecast: val }));
  const combined = [...histData, ...forecastData];
  const color = trendLineColor(skill.trend_direction);
  return (
    <ResponsiveContainer width="100%" height={200}>
      <LineChart data={combined} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
        <XAxis dataKey="period" tick={{ fontSize: 10, fill: '#94a3b8' }} tickLine={false} axisLine={false} />
        <YAxis tick={{ fontSize: 10, fill: '#94a3b8' }} tickLine={false} axisLine={false} tickFormatter={v => `${Number(v).toFixed(1)}%`} width={42} />
        <Tooltip formatter={(v: unknown) => [`${Number(v).toFixed(2)}%`, '']} contentStyle={{ fontSize: 11, borderRadius: 8 }} />
        {lastPoint && <ReferenceLine x={lastPoint.period} stroke="#94a3b8" strokeDasharray="4 4" label={{ value: 'Now', position: 'top', fontSize: 10, fill: '#94a3b8' }} />}
        <Line type="monotone" dataKey="demand_share_pct" stroke={color} strokeWidth={2} dot={false} connectNulls={false} />
        <Line type="monotone" dataKey="forecast" stroke={color} strokeWidth={2} strokeDasharray="5 3" dot={{ r: 3, fill: color }} connectNulls={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}

function SkillCard({ skill, expanded, onToggle }: { skill: EmergingSkillItem; expanded: boolean; onToggle: () => void }) {
  const color = trendLineColor(skill.trend_direction);
  return (
    <div className={`bg-white rounded-2xl border shadow-xs transition-all duration-200 overflow-hidden ${trendBorder(skill.trend_direction)}`}>
      <div className="p-5 cursor-pointer" onClick={onToggle}>
        <div className="flex items-center justify-between mb-3">
          <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-md bg-slate-100 text-slate-500">{skill.category}</span>
          <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${confidenceBadge(skill.confidence)}`}>{skill.confidence} confidence</span>
        </div>
        <h3 className="text-sm font-extrabold text-slate-900 mb-2 leading-tight">{titleCase(skill.skill_name)}</h3>
        <div className="flex items-center justify-between mb-3">
          <span className={`inline-flex items-center gap-1 text-xs font-bold px-2.5 py-1 rounded-full border ${trendBg(skill.trend_direction)}`}>
            {skill.trend_direction === 'rising' && <TrendingUp className="w-3 h-3" />}
            {skill.trend_direction === 'stable' && <Minus className="w-3 h-3" />}
            {skill.trend_direction === 'declining' && <TrendingDown className="w-3 h-3" />}
            {skill.trend_direction === 'rising' ? '↑ Rising' : skill.trend_direction === 'stable' ? '→ Stable' : '↓ Declining'}
          </span>
          <span className={`text-sm font-black ${skill.annualised_growth_pct > 0 ? 'text-emerald-700' : skill.annualised_growth_pct < 0 ? 'text-rose-700' : 'text-indigo-700'}`}>
            {skill.annualised_growth_pct > 0 ? '+' : ''}{skill.annualised_growth_pct.toFixed(1)}%/yr
          </span>
        </div>
        <div className="mb-3">
          <div className="flex justify-between text-[11px] text-slate-500 mb-1">
            <span>Current demand share</span>
            <span className="font-bold text-slate-700">{(skill.current_demand_share * 100).toFixed(2)}%</span>
          </div>
          <div className="w-full bg-slate-100 rounded-full h-1.5 overflow-hidden">
            <div className="h-1.5 rounded-full transition-all" style={{ width: `${Math.min(skill.current_demand_share * 200, 100)}%`, backgroundColor: color }} />
          </div>
        </div>
        <div className="mb-3 -mx-1"><Sparkline data={skill.historical_series} trend={skill.trend_direction} /></div>
        <div className="flex items-center justify-between text-[11px] text-slate-400">
          <span>{skill.data_periods} periods</span>
          <span className="text-slate-500 flex items-center gap-0.5">
            {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
            {expanded ? 'Less' : 'Detail'}
          </span>
        </div>
        <div className="flex gap-1.5 mt-3 flex-wrap">
          {skill.forecast_next_3m.map((val, i) => (
            <span key={i} className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 border border-slate-200">
              M+{i + 1}: {(val * 100).toFixed(2)}%
            </span>
          ))}
        </div>
      </div>
      {expanded && (
        <div className="border-t border-slate-100 px-5 pb-5 pt-4 space-y-4 bg-slate-50/60">
          <div>
            <h4 className="text-xs font-bold text-slate-700 mb-2 flex items-center gap-1.5">
              <Activity className="w-3.5 h-3.5 text-slate-500" /> Historical Demand + Forecast (dashed)
            </h4>
            <DetailChart skill={skill} />
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <div className="bg-white rounded-xl border border-slate-200 p-3">
              <div className="text-slate-500 mb-0.5">Total postings</div>
              <div className="font-extrabold text-slate-900 text-sm">{skill.total_posting_count.toLocaleString()}</div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-3">
              <div className="text-slate-500 mb-0.5">Forecast MAE</div>
              <div className="font-extrabold text-slate-900 text-sm">±{skill.forecast_mae != null ? (skill.forecast_mae * 100).toFixed(3) : 'N/A'}%</div>
            </div>
          </div>
          <p className="text-xs text-slate-600 leading-relaxed bg-white rounded-xl border border-slate-200 p-3">
            <strong>{titleCase(skill.skill_name)}</strong> shows a <strong>{skill.trend_direction}</strong> trend with {skill.data_periods} monthly observations.
            Annualised OLS slope: <strong>{skill.annualised_growth_pct > 0 ? '+' : ''}{skill.annualised_growth_pct.toFixed(1)}%/yr</strong>.
            Mean historical demand share: <strong>{skill.mean_demand_share_pct.toFixed(2)}%</strong>. Confidence: <strong>{skill.confidence}</strong>.
          </p>
        </div>
      )}
    </div>
  );
}

export default function EmergingSkillRadar() {
  const [skills, setSkills] = useState<EmergingSkillItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [trendFilters, setTrendFilters] = useState<Set<string>>(new Set(['rising', 'stable', 'declining']));
  const [searchText, setSearchText] = useState('');
  const [confidenceFilter, setConfidenceFilter] = useState('All');

  const fetchSkills = async () => {
    setLoading(true); setError(null);
    try { const res = await api.get('/analytics/emerging?limit=30'); setSkills(Array.isArray(res.data) ? res.data : []); }
    catch (err: any) { setError(err?.response?.data?.detail || err?.message || 'Failed to load data.'); }
    finally { setLoading(false); }
  };
  useEffect(() => { fetchSkills(); }, []);

  const toggleTrend = (trend: string) => {
    setTrendFilters(prev => { const next = new Set(prev); if (next.has(trend)) { if (next.size > 1) next.delete(trend); } else next.add(trend); return next; });
  };

  const filtered = useMemo(() => skills.filter(s => {
    if (!trendFilters.has(s.trend_direction)) return false;
    if (confidenceFilter !== 'All' && s.confidence !== confidenceFilter) return false;
    if (searchText.trim() && !s.skill_name.toLowerCase().includes(searchText.toLowerCase()) && !s.category.toLowerCase().includes(searchText.toLowerCase())) return false;
    return true;
  }), [skills, trendFilters, searchText, confidenceFilter]);

  const stats = useMemo(() => ({
    total: skills.length,
    rising: skills.filter(s => s.trend_direction === 'rising').length,
    stable: skills.filter(s => s.trend_direction === 'stable').length,
    declining: skills.filter(s => s.trend_direction === 'declining').length,
  }), [skills]);

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      <div className="bg-gradient-to-br from-slate-900 via-emerald-950 to-slate-900 rounded-3xl p-8 text-white shadow-xl relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-emerald-500/15 via-transparent to-transparent pointer-events-none" />
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/20 text-emerald-300 text-xs font-semibold mb-4 border border-emerald-500/30">
            <Sparkles className="w-3.5 h-3.5" /><span>Live India Job Market Intelligence</span>
          </div>
          <h1 className="text-3xl font-extrabold tracking-tight mb-2">Emerging Skill Radar</h1>
          <p className="text-slate-300 text-sm leading-relaxed mb-4">
            24-month real India job posting data processed through OLS linear regression and 3-month linear forecasting.
            Demand share trends reveal which skills are accelerating, plateauing, or declining across the India tech hiring market.
          </p>
          <div className="flex items-start gap-2 p-3 bg-white/10 rounded-2xl border border-white/10 text-xs text-slate-300 max-w-xl">
            <Database className="w-4 h-4 text-emerald-300 shrink-0 mt-0.5" />
            <span><strong>Data:</strong> Jan 2023–Dec 2024, 5,000 India job postings. Growth rates via OLS linear regression on monthly demand observations.</span>
          </div>
        </div>
      </div>

      {loading ? <LoadingSpinner message="Fetching emerging skill trends from India job market data..." /> : error ? <ErrorMessage message={error} onRetry={fetchSkills} /> : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs text-center">
              <div className="text-2xl font-extrabold text-slate-900">{stats.total}</div>
              <div className="text-xs text-slate-500 mt-0.5">Total Skills</div>
            </div>
            <div className="bg-emerald-50 rounded-2xl border border-emerald-200 p-4 shadow-xs text-center">
              <div className="text-2xl font-extrabold text-emerald-700">{stats.rising}</div>
              <div className="text-xs text-emerald-600 mt-0.5 flex items-center justify-center gap-1"><TrendingUp className="w-3 h-3" /> Rising</div>
            </div>
            <div className="bg-indigo-50 rounded-2xl border border-indigo-200 p-4 shadow-xs text-center">
              <div className="text-2xl font-extrabold text-indigo-700">{stats.stable}</div>
              <div className="text-xs text-indigo-600 mt-0.5 flex items-center justify-center gap-1"><Minus className="w-3 h-3" /> Stable</div>
            </div>
            <div className="bg-rose-50 rounded-2xl border border-rose-200 p-4 shadow-xs text-center">
              <div className="text-2xl font-extrabold text-rose-700">{stats.declining}</div>
              <div className="text-xs text-rose-600 mt-0.5 flex items-center justify-center gap-1"><TrendingDown className="w-3 h-3" /> Declining</div>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-4">
            <div className="flex flex-wrap items-center gap-3">
              <div className="flex items-center gap-2">
                <Filter className="w-4 h-4 text-slate-400" />
                {(['rising', 'stable', 'declining'] as const).map(t => (
                  <button key={t} onClick={() => toggleTrend(t)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold border transition-all ${trendFilters.has(t) ? t === 'rising' ? 'bg-emerald-600 text-white border-emerald-600' : t === 'stable' ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-rose-600 text-white border-rose-600' : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-50'}`}>
                    {t === 'rising' ? '↑ Rising' : t === 'stable' ? '→ Stable' : '↓ Declining'}
                  </button>
                ))}
              </div>
              <div className="relative flex-1 min-w-48">
                <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input type="text" placeholder="Search skill or category..." value={searchText} onChange={e => setSearchText(e.target.value)}
                  className="w-full pl-9 pr-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none focus:ring-2 focus:ring-emerald-500 focus:bg-white" />
              </div>
              <select value={confidenceFilter} onChange={e => setConfidenceFilter(e.target.value)}
                className="px-3 py-2 bg-slate-50 border border-slate-200 rounded-xl text-xs font-semibold text-slate-700 focus:outline-none">
                <option value="All">All Confidence</option>
                <option value="High">High</option>
                <option value="Medium">Medium</option>
                <option value="Low">Low</option>
              </select>
              <span className="text-xs text-slate-400 ml-auto">{filtered.length} of {skills.length} skills</span>
            </div>
          </div>

          {filtered.length === 0 ? (
            <div className="text-center py-16 text-slate-400 text-sm">No skills match current filters.</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
              {filtered.map(skill => (
                <SkillCard key={skill.skill_id} skill={skill} expanded={expandedId === skill.skill_id} onToggle={() => setExpandedId(expandedId === skill.skill_id ? null : skill.skill_id)} />
              ))}
            </div>
          )}

          <div className="flex items-start gap-3 p-4 bg-slate-50 border border-slate-200 rounded-2xl text-xs text-slate-500">
            <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              <strong className="text-slate-700">Methodology:</strong> Growth rates via OLS linear regression on monthly demand share observations.
              Confidence: High ≥18 periods, Medium ≥12, Low &lt;12. Forecast uses linear extrapolation.
              Data: 5,000 India job postings, Jan 2023–Dec 2024. Not financial advice.
            </p>
          </div>
        </>
      )}
    </div>
  );
}
