import React, { useState, useEffect, useMemo } from 'react';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { TrendingUp, TrendingDown, Minus, Info, ChevronDown, ChevronUp, Sparkles, Target, BarChart2, ArrowUpDown, BookOpen, Zap, Network, Database } from 'lucide-react';
import api from '../services/api';
import { useStudent } from '../context/StudentContext';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';

interface FactorDetail { weight: number; raw_value: number; contribution_pts: number; explanation: string; trend?: string; annualised_growth_pct?: number; }
interface FB { demand_frequency: FactorDetail; onet_importance: FactorDetail; forecast_momentum: FactorDetail; graph_connectivity: FactorDetail; }
interface RankedSkill { skill_id: number; skill_name: string; category: string; composite_score: number; priority_rank: number; formula: string; factor_breakdown: FB; reasoning: string; demand_pct: number; forecast_trend: string; graph_degree: number; }
interface PriorityResponse { career_title: string; total_missing: number; formula_explanation: string; factor_weights: Record<string, number>; ranked_skills: RankedSkill[]; }

function titleCase(s: string) { return s.split(' ').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' '); }
function scoreColor(n: number) { return n >= 70 ? '#10b981' : n >= 45 ? '#f59e0b' : '#f43f5e'; }
function scoreBarCls(n: number) { return n >= 70 ? 'bg-emerald-500' : n >= 45 ? 'bg-amber-500' : 'bg-rose-500'; }
function trendIcon(t: string) {
  if (t === 'rising') return <TrendingUp className="w-3 h-3 text-emerald-600" />;
  if (t === 'declining') return <TrendingDown className="w-3 h-3 text-rose-600" />;
  return <Minus className="w-3 h-3 text-indigo-500" />;
}
function trendBadge(t: string) {
  if (t === 'rising') return <span className="inline-flex items-center gap-0.5 text-[10px] font-bold px-1.5 py-0.5 rounded-full bg-emerald-100 text-emerald-700 border border-emerald-200"><TrendingUp className="w-2.5 h-2.5" />↑</span>;
  if (t === 'declining') return <span className="inline-flex items-center gap-0.5 text-[10px] font-bold px-1.5 py-0.5 rounded-full bg-rose-100 text-rose-700 border border-rose-200"><TrendingDown className="w-2.5 h-2.5" />↓</span>;
  return <span className="inline-flex items-center gap-0.5 text-[10px] font-bold px-1.5 py-0.5 rounded-full bg-indigo-100 text-indigo-700 border border-indigo-200"><Minus className="w-2.5 h-2.5" />→</span>;
}

function MiniBar({ pts, max }: { pts: number; max: number }) {
  return <div className="w-full bg-slate-100 rounded-full h-1 mt-0.5 overflow-hidden"><div className="h-1 rounded-full bg-indigo-400 transition-all" style={{ width: `${max > 0 ? Math.min((pts / max) * 100, 100) : 0}%` }} /></div>;
}

const FACTORS = [
  { key: 'demand_frequency' as const, label: 'Demand Frequency', weight: 0.35, icon: <Database className="w-4 h-4 text-blue-600" />, bg: 'bg-blue-50', border: 'border-blue-200', badge: 'bg-blue-100 text-blue-800 border-blue-200' },
  { key: 'onet_importance' as const, label: 'ONET Importance', weight: 0.25, icon: <BookOpen className="w-4 h-4 text-purple-600" />, bg: 'bg-purple-50', border: 'border-purple-200', badge: 'bg-purple-100 text-purple-800 border-purple-200' },
  { key: 'forecast_momentum' as const, label: 'Forecast Momentum', weight: 0.25, icon: <TrendingUp className="w-4 h-4 text-emerald-600" />, bg: 'bg-emerald-50', border: 'border-emerald-200', badge: 'bg-emerald-100 text-emerald-800 border-emerald-200' },
  { key: 'graph_connectivity' as const, label: 'Graph Connectivity', weight: 0.15, icon: <Network className="w-4 h-4 text-amber-600" />, bg: 'bg-amber-50', border: 'border-amber-200', badge: 'bg-amber-100 text-amber-800 border-amber-200' },
];

function BreakdownPanel({ skill }: { skill: RankedSkill }) {
  const fb = skill.factor_breakdown;
  return (
    <div className="bg-slate-50 border border-slate-200 rounded-2xl p-5 space-y-4">
      <div className="text-xs font-bold text-slate-700 flex items-center gap-2"><Zap className="w-4 h-4 text-amber-500" />Full Breakdown — {titleCase(skill.skill_name)}</div>
      <div className="font-mono text-xs bg-white border border-slate-200 rounded-xl p-3 text-slate-700">{skill.formula}</div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {FACTORS.map(f => {
          const d = fb[f.key];
          if (!d) return null;
          return (
            <div key={f.key} className={`${f.bg} ${f.border} border rounded-xl p-3 space-y-1.5`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-1.5">{f.icon}<span className="text-xs font-bold text-slate-800">{f.label}</span></div>
                <span className={`text-[10px] font-extrabold px-1.5 py-0.5 rounded-full border ${f.badge}`}>{(f.weight * 100).toFixed(0)}%</span>
              </div>
              <div className="grid grid-cols-3 gap-2 text-[11px]">
                <div><span className="text-slate-500 block">Raw</span><span className="font-bold">{d.raw_value.toFixed(3)}</span></div>
                <div><span className="text-slate-500 block">Weight</span><span className="font-bold">×{d.weight.toFixed(2)}</span></div>
                <div><span className="text-slate-500 block">Points</span><span className="font-extrabold">+{d.contribution_pts.toFixed(1)}</span></div>
              </div>
              <p className="text-[11px] text-slate-600 leading-snug">{d.explanation}</p>
              {f.key === 'forecast_momentum' && d.trend && (
                <div className="flex items-center gap-2 text-[11px]">
                  {trendBadge(d.trend)}
                  {d.annualised_growth_pct != null && <span className="text-slate-600">{d.annualised_growth_pct > 0 ? '+' : ''}{d.annualised_growth_pct.toFixed(1)}%/yr</span>}
                </div>
              )}
            </div>
          );
        })}
      </div>
      <div className="flex flex-wrap gap-3 text-xs">
        <div className="bg-white border border-slate-200 rounded-xl px-3 py-2"><span className="text-slate-500">Demand %</span><span className="ml-2 font-bold">{skill.demand_pct.toFixed(1)}%</span></div>
        <div className="bg-white border border-slate-200 rounded-xl px-3 py-2"><span className="text-slate-500">Graph degree</span><span className="ml-2 font-bold">{skill.graph_degree}</span></div>
        <div className="bg-white border border-slate-200 rounded-xl px-3 py-2"><span className="text-slate-500">Forecast trend</span><span className="ml-2">{trendBadge(skill.forecast_trend)}</span></div>
      </div>
      <div className="text-xs text-slate-600 bg-white border border-slate-200 rounded-xl p-3 leading-relaxed">
        <strong>Reasoning:</strong> {skill.reasoning}
      </div>
    </div>
  );
}

type SortKey = 'priority_rank' | 'composite_score' | 'demand_pct';

export default function SkillGapPriorityScore() {
  const { targetCareer, studentSkills } = useStudent();
  const [result, setResult] = useState<PriorityResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [sortKey, setSortKey] = useState<SortKey>('priority_rank');
  const [sortAsc, setSortAsc] = useState(true);

  const careerId = targetCareer?.career_id ?? 1024;
  const candidateSkills = studentSkills.map(s => s.skill_name);

  const fetchData = async () => {
    setLoading(true); setError(null); setExpandedId(null);
    try {
      const r = await api.post('/features/skill-gap-priority', { career_id: careerId, candidate_skills: candidateSkills });
      setResult(r.data);
    } catch (err: any) { setError(err?.response?.data?.detail || err?.message || 'Failed to load data.'); }
    finally { setLoading(false); }
  };
  useEffect(() => { fetchData(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const sorted = useMemo(() => {
    if (!result) return [];
    return [...result.ranked_skills].sort((a, b) => {
      const va = sortKey === 'priority_rank' ? a.priority_rank : sortKey === 'composite_score' ? a.composite_score : a.demand_pct;
      const vb = sortKey === 'priority_rank' ? b.priority_rank : sortKey === 'composite_score' ? b.composite_score : b.demand_pct;
      return sortAsc ? va - vb : vb - va;
    });
  }, [result, sortKey, sortAsc]);

  const toggleSort = (key: SortKey) => { if (sortKey === key) setSortAsc(v => !v); else { setSortKey(key); setSortAsc(key === 'priority_rank'); } };

  const maxContrib = useMemo(() => {
    if (!result) return 1;
    let max = 0;
    for (const sk of result.ranked_skills) for (const fk of Object.keys(sk.factor_breakdown) as (keyof FB)[]) max = Math.max(max, sk.factor_breakdown[fk].contribution_pts);
    return max || 1;
  }, [result]);

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      <div className="bg-gradient-to-br from-slate-900 via-violet-950 to-slate-900 rounded-3xl p-8 text-white shadow-xl relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-violet-500/15 via-transparent to-transparent pointer-events-none" />
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-violet-500/20 text-violet-300 text-xs font-semibold mb-4 border border-violet-500/30">
            <Sparkles className="w-3.5 h-3.5" />Transparent 4-Factor Scoring
          </div>
          <h1 className="text-3xl font-extrabold tracking-tight mb-2">Skill Gap Priority Score</h1>
          <p className="text-slate-300 text-sm leading-relaxed">
            Missing skills ranked by a 4-factor composite formula. Every score component is fully shown — no black box.
            Prioritise your learning using real India market demand, O*NET importance, forecast momentum, and graph connectivity.
          </p>
        </div>
      </div>

      {/* Formula Card */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-4">
        <div className="flex items-center gap-2"><Zap className="w-5 h-5 text-amber-500" /><h2 className="text-sm font-bold text-slate-800">Priority Score Formula</h2></div>
        <div className="bg-slate-900 rounded-2xl p-5 font-mono text-sm text-slate-100 overflow-x-auto">
          <div className="text-slate-400 text-xs mb-2 font-sans">composite_score (0–100) =</div>
          <div className="flex flex-wrap gap-2 items-center">
            <span className="px-3 py-1.5 rounded-xl bg-blue-900/60 text-blue-200 border border-blue-700 font-bold whitespace-nowrap">0.35 × Demand Frequency</span>
            <span className="text-slate-500">+</span>
            <span className="px-3 py-1.5 rounded-xl bg-purple-900/60 text-purple-200 border border-purple-700 font-bold whitespace-nowrap">0.25 × ONET Importance</span>
            <span className="text-slate-500">+</span>
            <span className="px-3 py-1.5 rounded-xl bg-emerald-900/60 text-emerald-200 border border-emerald-700 font-bold whitespace-nowrap">0.25 × Forecast Momentum</span>
            <span className="text-slate-500">+</span>
            <span className="px-3 py-1.5 rounded-xl bg-amber-900/60 text-amber-200 border border-amber-700 font-bold whitespace-nowrap">0.15 × Graph Connectivity</span>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {[
            { label: 'Demand Frequency', w: '35%', c: 'bg-blue-100 text-blue-800 border-blue-200', desc: 'How often this skill appears in India job postings' },
            { label: 'ONET Importance', w: '25%', c: 'bg-purple-100 text-purple-800 border-purple-200', desc: 'O*NET 31.0 occupational importance rating (0–1)' },
            { label: 'Forecast Momentum', w: '25%', c: 'bg-emerald-100 text-emerald-800 border-emerald-200', desc: '24-month linear regression growth trend' },
            { label: 'Graph Connectivity', w: '15%', c: 'bg-amber-100 text-amber-800 border-amber-200', desc: 'Degree centrality in the skill co-occurrence graph' },
          ].map(f => (
            <div key={f.label} className={`flex items-center gap-2 px-3 py-2 rounded-xl border text-xs font-semibold ${f.c}`} title={f.desc}>
              <span className="font-black text-sm">{f.w}</span><span>{f.label}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Context */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="text-xs font-semibold text-slate-500">Analyzing gaps for:</div>
            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2"><Target className="w-4 h-4 text-violet-600" /><span className="font-bold text-slate-900 text-sm">{targetCareer?.title ?? 'Data Scientist (default)'}</span></div>
              <span className="text-slate-300">|</span>
              <div className="text-xs text-slate-500">Your skills: <span className="font-semibold text-slate-700">{studentSkills.map(s => s.skill_name).slice(0, 4).join(', ') || 'None set'}</span></div>
            </div>
          </div>
          <button onClick={fetchData} disabled={loading} className="px-5 py-2.5 bg-violet-600 hover:bg-violet-500 disabled:opacity-50 text-white rounded-xl text-sm font-bold transition-all shadow-xs flex items-center gap-2">
            {loading ? 'Analyzing...' : 'Run Analysis'}<Sparkles className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      {loading && <LoadingSpinner message="Computing 4-factor composite priority scores..." />}
      {error && <ErrorMessage message={error} onRetry={fetchData} />}

      {!loading && !error && result && (
        <>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-base font-extrabold text-slate-900">{result.total_missing} Missing Skills Ranked</h2>
              <p className="text-xs text-slate-500">for <strong>{result.career_title}</strong></p>
            </div>
          </div>

          <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
            {/* Table */}
            <div className="xl:col-span-2 space-y-4">
              <div className="bg-white rounded-2xl border border-slate-200 shadow-xs overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase tracking-wider font-semibold">
                      <tr>
                        <th className="py-3 px-3 text-center w-10">
                          <button onClick={() => toggleSort('priority_rank')} className="flex items-center gap-1 hover:text-slate-700">#<ArrowUpDown className="w-2.5 h-2.5" /></button>
                        </th>
                        <th className="py-3 px-3">Skill</th>
                        <th className="py-3 px-3 min-w-[100px]">
                          <button onClick={() => toggleSort('composite_score')} className="flex items-center gap-1 hover:text-slate-700">Score<ArrowUpDown className="w-2.5 h-2.5" /></button>
                        </th>
                        <th className="py-3 px-3 hidden md:table-cell">Demand</th>
                        <th className="py-3 px-3 hidden md:table-cell">ONET</th>
                        <th className="py-3 px-3 hidden md:table-cell">Forecast</th>
                        <th className="py-3 px-3 hidden lg:table-cell">Graph</th>
                        <th className="py-3 px-3 hidden lg:table-cell" />
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {sorted.map(sk => {
                        const isExp = expandedId === sk.skill_id;
                        const fb = sk.factor_breakdown;
                        return (
                          <React.Fragment key={sk.skill_id}>
                            <tr onClick={() => setExpandedId(isExp ? null : sk.skill_id)} className="hover:bg-slate-50/80 cursor-pointer transition-colors">
                              <td className="py-3 px-3 text-center font-extrabold text-slate-500 font-mono">#{sk.priority_rank}</td>
                              <td className="py-3 px-3">
                                <div className="font-bold text-slate-900 leading-tight">{titleCase(sk.skill_name)}</div>
                                <span className="text-[10px] text-slate-400 uppercase font-semibold">{sk.category}</span>
                              </td>
                              <td className="py-3 px-3">
                                <div className="flex items-center gap-2">
                                  <span className="font-extrabold text-slate-900 w-8 shrink-0">{sk.composite_score.toFixed(0)}</span>
                                  <div className="flex-1 bg-slate-100 rounded-full h-2 overflow-hidden min-w-[60px]">
                                    <div className={`h-2 rounded-full transition-all ${scoreBarCls(sk.composite_score)}`} style={{ width: `${sk.composite_score}%` }} />
                                  </div>
                                </div>
                              </td>
                              <td className="py-3 px-3 hidden md:table-cell">
                                <div className="font-semibold text-slate-700">+{fb.demand_frequency.contribution_pts.toFixed(1)}</div>
                                <MiniBar pts={fb.demand_frequency.contribution_pts} max={maxContrib} />
                              </td>
                              <td className="py-3 px-3 hidden md:table-cell">
                                <div className="font-semibold text-slate-700">+{fb.onet_importance.contribution_pts.toFixed(1)}</div>
                                <MiniBar pts={fb.onet_importance.contribution_pts} max={maxContrib} />
                              </td>
                              <td className="py-3 px-3 hidden md:table-cell">
                                <div className="flex items-center gap-1.5">
                                  <span className="font-semibold text-slate-700">+{fb.forecast_momentum.contribution_pts.toFixed(1)}</span>
                                  {trendBadge(sk.forecast_trend)}
                                </div>
                                <MiniBar pts={fb.forecast_momentum.contribution_pts} max={maxContrib} />
                              </td>
                              <td className="py-3 px-3 hidden lg:table-cell">
                                <div className="font-semibold text-slate-700">+{fb.graph_connectivity.contribution_pts.toFixed(1)}</div>
                                <MiniBar pts={fb.graph_connectivity.contribution_pts} max={maxContrib} />
                              </td>
                              <td className="py-3 px-3 hidden lg:table-cell">
                                <span className="text-[10px] text-indigo-500 font-semibold">
                                  {isExp ? <ChevronUp className="w-3 h-3 inline" /> : <ChevronDown className="w-3 h-3 inline" />}
                                </span>
                              </td>
                            </tr>
                            {isExp && (
                              <tr><td colSpan={8} className="p-4 bg-slate-50/60"><BreakdownPanel skill={sk} /></td></tr>
                            )}
                          </React.Fragment>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>

            {/* Chart sidebar */}
            <div className="xl:col-span-1 space-y-4">
              <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-5">
                <h3 className="text-xs font-bold text-slate-700 mb-3 flex items-center gap-2"><BarChart2 className="w-4 h-4 text-indigo-500" />Top 10 by Priority Score</h3>
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={result.ranked_skills.slice(0, 10)} layout="vertical" margin={{ top: 0, right: 8, bottom: 0, left: 8 }}>
                    <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 10 }} tickLine={false} axisLine={false} />
                    <YAxis type="category" dataKey="skill_name" tick={{ fontSize: 10 }} tickLine={false} axisLine={false} width={90}
                      tickFormatter={v => titleCase(v).substring(0, 13) + (v.length > 13 ? '…' : '')} />
                    <Tooltip formatter={(v: unknown) => [`${Number(v).toFixed(1)} pts`, 'Score']} contentStyle={{ fontSize: 11, borderRadius: 8 }} />
                    <Bar dataKey="composite_score" radius={[0, 4, 4, 0]}>
                      {result.ranked_skills.slice(0, 10).map(e => <Cell key={e.skill_id} fill={scoreColor(e.composite_score)} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-4 text-xs text-slate-600 leading-relaxed space-y-2">
                <div className="font-bold text-slate-800 flex items-center gap-1.5"><Info className="w-3.5 h-3.5 text-slate-500" />Methodology</div>
                <p>{result.formula_explanation}</p>
              </div>
            </div>
          </div>

          <div className="flex items-start gap-3 p-4 bg-slate-50 border border-slate-200 rounded-2xl text-xs text-slate-500">
            <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
            <p className="leading-relaxed">
              <strong className="text-slate-700">Data sources:</strong> Demand frequency from 5,000 India job postings (Jan 2023–Dec 2024).
              ONET importance from O*NET 31.0. Forecast from 24-month OLS regression. Graph edges from skill co-occurrence analysis.
              Scores are relative ranks — not percentages of job readiness.
            </p>
          </div>
        </>
      )}
    </div>
  );
}
