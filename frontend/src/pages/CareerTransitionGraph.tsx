import React, { useState, useEffect, useRef, useCallback } from 'react';
import { ArrowRight, Search, Info, CheckCircle, PlusCircle, SlidersHorizontal, Sparkles, ChevronRight, Zap } from 'lucide-react';
import api from '../services/api';
import { useStudent } from '../context/StudentContext';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';

interface PathNode { career_id: number; title: string; posting_count: number; hop: number; }
interface PathEdge { from_id: number; from_title: string; to_id: number; to_title: string; jaccard: number; transfer_pct: number; shared_skills: string[]; skills_to_acquire: string[]; estimated_effort: string; posting_count: number; }
interface TransitionPath { path_id: string | number; hops: number; total_transfer_pct: number; nodes: PathNode[]; edges: PathEdge[]; }
interface TransitionResponse { source_career_id: number; source_title: string; paths: TransitionPath[]; total_paths_found: number; methodology: string; }
interface CareerItem { career_id: number; title: string; posting_count?: number; }

function titleCase(str: string) { return str.split(' ').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' '); }

function hopColors(h: number) {
  if (h === 1) return { label: 'bg-emerald-600', bg: 'bg-emerald-50 border-emerald-200', text: 'text-emerald-700', chip: 'bg-emerald-100 text-emerald-800 border-emerald-300' };
  if (h === 2) return { label: 'bg-indigo-600', bg: 'bg-indigo-50 border-indigo-200', text: 'text-indigo-700', chip: 'bg-indigo-100 text-indigo-800 border-indigo-300' };
  return { label: 'bg-violet-600', bg: 'bg-violet-50 border-violet-200', text: 'text-violet-700', chip: 'bg-violet-100 text-violet-800 border-violet-300' };
}

function CareerSearchInput({ value, onChange, onSelect, placeholder }: { value: string; onChange: (v: string) => void; onSelect: (c: CareerItem) => void; placeholder?: string }) {
  const [results, setResults] = useState<CareerItem[]>([]);
  const [busy, setBusy] = useState(false);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const ref = useRef<HTMLDivElement>(null);

  const search = useCallback(async (q: string) => {
    if (q.trim().length < 2) { setResults([]); return; }
    setBusy(true);
    try { const r = await api.get(`/careers/search?q=${encodeURIComponent(q)}`); setResults((Array.isArray(r.data) ? r.data : []).slice(0, 8)); }
    catch { setResults([]); }
    finally { setBusy(false); }
  }, []);

  const handleChange = (v: string) => { onChange(v); if (timer.current) clearTimeout(timer.current); timer.current = setTimeout(() => search(v), 280); };

  useEffect(() => {
    const h = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setResults([]); };
    document.addEventListener('mousedown', h); return () => document.removeEventListener('mousedown', h);
  }, []);

  return (
    <div ref={ref} className="relative">
      <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
      <input type="text" value={value} onChange={e => handleChange(e.target.value)} placeholder={placeholder || 'Search career...'} className="w-full pl-9 pr-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:bg-white" />
      {(results.length > 0 || busy) && (
        <div className="absolute top-full left-0 right-0 mt-1 bg-white border border-slate-200 rounded-xl shadow-lg z-30 max-h-56 overflow-y-auto">
          {busy && <div className="p-3 text-xs text-slate-400 text-center">Searching...</div>}
          {results.map(c => (
            <button key={c.career_id} onClick={() => { onSelect(c); setResults([]); }} className="w-full px-4 py-2.5 hover:bg-indigo-50 text-left text-sm font-medium text-slate-800 flex items-center justify-between">
              <span>{c.title}</span>
              {c.posting_count != null && <span className="text-[11px] text-slate-400">{c.posting_count.toLocaleString()} jobs</span>}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function EdgeDetailPanel({ edge, hops, onClose }: { edge: PathEdge; hops: number; onClose: () => void }) {
  return (
    <div className="bg-white rounded-2xl border border-slate-200 shadow-md p-6 space-y-5">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="font-extrabold text-slate-900 text-sm flex items-center gap-2"><Zap className="w-4 h-4 text-amber-500" />{edge.from_title} → {edge.to_title}</h3>
          <p className="text-xs text-slate-500 mt-0.5">Jaccard similarity: <strong>{(edge.jaccard * 100).toFixed(1)}%</strong> — proportion of skills shared between both roles.</p>
        </div>
        <button onClick={onClose} className="text-slate-400 hover:text-slate-600 text-xs font-semibold px-2 py-1 rounded-lg hover:bg-slate-100">Close ✕</button>
      </div>
      <div className="grid grid-cols-3 gap-3">
        <div className="bg-slate-50 rounded-xl p-3 text-center border border-slate-200"><div className="text-lg font-extrabold text-slate-900">{edge.transfer_pct.toFixed(1)}%</div><div className="text-[10px] text-slate-500">Transfer %</div></div>
        <div className="bg-slate-50 rounded-xl p-3 text-center border border-slate-200"><div className="text-lg font-extrabold text-slate-900">{(edge.jaccard * 100).toFixed(1)}%</div><div className="text-[10px] text-slate-500">Jaccard</div></div>
        <div className="bg-amber-50 rounded-xl p-3 text-center border border-amber-200"><div className="text-sm font-extrabold text-amber-800">{edge.estimated_effort}</div><div className="text-[10px] text-amber-600">Est. Effort</div></div>
      </div>
      {edge.shared_skills.length > 0 && (
        <div>
          <h4 className="text-xs font-bold text-slate-700 mb-2 flex items-center gap-1.5"><CheckCircle className="w-3.5 h-3.5 text-emerald-600" />Shared Skills ({edge.shared_skills.length})</h4>
          <div className="flex flex-wrap gap-1.5">{edge.shared_skills.map((s, i) => <span key={i} className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 border border-emerald-200">{titleCase(s)}</span>)}</div>
        </div>
      )}
      {edge.skills_to_acquire.length > 0 && (
        <div>
          <h4 className="text-xs font-bold text-slate-700 mb-2 flex items-center gap-1.5"><PlusCircle className="w-3.5 h-3.5 text-amber-500" />Skills to Acquire ({edge.skills_to_acquire.length})</h4>
          <div className="flex flex-wrap gap-1.5">{edge.skills_to_acquire.map((s, i) => <span key={i} className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-amber-100 text-amber-800 border border-amber-200">{titleCase(s)}</span>)}</div>
        </div>
      )}
      <div className="text-xs text-slate-600 bg-slate-50 rounded-xl border border-slate-200 p-3 leading-relaxed space-y-1">
        <p><strong>Transfer %</strong>: Proportion of target role skills covered by source role.</p>
        <p><strong>Jaccard Score</strong>: Intersection over union of skill sets. Higher = more overlap.</p>
      </div>
    </div>
  );
}

function PathRow({ path, selectedKey, onEdgeClick }: { path: TransitionPath; selectedKey: string | null; onEdgeClick: (key: string, edge: PathEdge, hops: number) => void }) {
  const c = hopColors(path.hops);
  return (
    <div className={`bg-white rounded-2xl border p-4 shadow-xs ${c.bg}`}>
      <div className="flex items-center justify-between mb-3">
        <span className={`text-[10px] font-extrabold uppercase tracking-wider px-2 py-0.5 rounded-full text-white ${c.label}`}>{path.hops}-Hop Path</span>
        <span className="text-[11px] text-slate-500 font-semibold">Total transfer: <strong className={c.text}>{path.total_transfer_pct.toFixed(1)}%</strong></span>
      </div>
      <div className="flex items-center gap-1 overflow-x-auto pb-2 flex-wrap">
        {path.nodes.map((node, idx) => (
          <React.Fragment key={node.career_id}>
            <div className={`flex-shrink-0 rounded-xl border-2 p-3 text-center min-w-[110px] max-w-[150px] ${idx === 0 ? 'bg-slate-900 border-slate-700 text-white' : c.bg + ' border-current'}`}>
              <div className={`text-xs font-extrabold leading-tight ${idx === 0 ? 'text-white' : c.text}`}>{titleCase(node.title)}</div>
              <div className={`text-[10px] mt-1 ${idx === 0 ? 'text-slate-400' : 'opacity-60'}`}>{node.posting_count?.toLocaleString()} jobs</div>
            </div>
            {idx < path.edges.length && (() => {
              const edge = path.edges[idx];
              const key = `${path.path_id}-${edge.from_id}-${edge.to_id}`;
              const sel = selectedKey === key;
              return (
                <button key={key} onClick={() => onEdgeClick(key, edge, path.hops)} title="Click to see details"
                  className={`flex flex-col items-center gap-0.5 px-1.5 cursor-pointer transition-all ${sel ? 'scale-105' : 'hover:scale-105 opacity-80 hover:opacity-100'}`}>
                  <div className="flex items-center gap-0.5">
                    <div className="h-px w-5 bg-slate-300" />
                    <span className={`text-[10px] font-black px-1.5 py-0.5 rounded-md border whitespace-nowrap ${sel ? c.label + ' text-white border-transparent' : c.chip}`}>{edge.transfer_pct.toFixed(0)}%</span>
                    <div className="h-px w-3 bg-slate-300" />
                    <ChevronRight className="w-3 h-3 text-slate-400" />
                  </div>
                  <div className="text-[9px] text-slate-400 font-semibold">{edge.shared_skills.length} shared</div>
                </button>
              );
            })()}
          </React.Fragment>
        ))}
      </div>
    </div>
  );
}

const DEFAULT: CareerItem = { career_id: 1032, title: 'Data Analyst' };

export default function CareerTransitionGraph() {
  const { targetCareer } = useStudent();
  const [source, setSource] = useState<CareerItem | null>(null);
  const [sourceQuery, setSourceQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<TransitionResponse | null>(null);
  const [maxHops, setMaxHops] = useState(3);
  const [minOverlap, setMinOverlap] = useState(20);
  const [targetFilter, setTargetFilter] = useState('');
  const [selKey, setSelKey] = useState<string | null>(null);
  const [selEdge, setSelEdge] = useState<{ edge: PathEdge; hops: number } | null>(null);

  const fetchPaths = useCallback(async (career: CareerItem) => {
    setLoading(true); setError(null); setSelKey(null); setSelEdge(null);
    try {
      const r = await api.get(`/features/career-transition-path/${career.career_id}?min_overlap=${minOverlap / 100}&max_hops=${maxHops}`);
      setData(r.data);
    } catch (err: any) { setError(err?.response?.data?.detail || err?.message || 'Failed to load paths.'); }
    finally { setLoading(false); }
  }, [minOverlap, maxHops]);

  useEffect(() => {
    const init = targetCareer ? { career_id: targetCareer.career_id, title: targetCareer.title } : DEFAULT;
    setSource(init); setSourceQuery(init.title); fetchPaths(init);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleSelect = (c: CareerItem) => { setSource(c); setSourceQuery(c.title); fetchPaths(c); };
  const handleEdgeClick = (key: string, edge: PathEdge, hops: number) => {
    if (selKey === key) { setSelKey(null); setSelEdge(null); } else { setSelKey(key); setSelEdge({ edge, hops }); }
  };

  const filtered = (data?.paths ?? []).filter(p => {
    if (p.hops > maxHops) return false;
    if (targetFilter.trim()) {
      const q = targetFilter.toLowerCase();
      if (!p.nodes.some(n => n.title.toLowerCase().includes(q))) return false;
    }
    return true;
  });

  const groups: Record<number, TransitionPath[]> = {};
  for (const p of filtered) { groups[p.hops] = groups[p.hops] || []; groups[p.hops].push(p); }

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      <div className="bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 rounded-3xl p-8 text-white shadow-xl relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_at_top_right,_var(--tw-gradient-stops))] from-indigo-500/15 via-transparent to-transparent pointer-events-none" />
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-indigo-500/20 text-indigo-300 text-xs font-semibold mb-4 border border-indigo-500/30">
            <Sparkles className="w-3.5 h-3.5" />Knowledge Graph BFS Analysis
          </div>
          <h1 className="text-3xl font-extrabold tracking-tight mb-2">Career Transition Graph</h1>
          <p className="text-slate-300 text-sm leading-relaxed">
            Step-by-step career pathways through shared skills. BFS on the skill knowledge graph — edges are Jaccard similarity between role skill sets.
            Click any edge arrow to see shared skills and what you need to acquire.
          </p>
        </div>
      </div>

      <div className="bg-white rounded-2xl border border-slate-200 shadow-xs p-6 space-y-5">
        <div className="flex items-center gap-2 mb-1"><SlidersHorizontal className="w-4 h-4 text-slate-500" /><span className="text-sm font-bold text-slate-800">Transition Explorer</span></div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1.5">Source Career</label>
            <CareerSearchInput value={sourceQuery} onChange={setSourceQuery} onSelect={handleSelect} placeholder="e.g. Data Analyst" />
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1.5">Max Hops</label>
            <div className="flex gap-1.5">
              {[1, 2, 3].map(h => (
                <button key={h} onClick={() => setMaxHops(h)} className={`flex-1 py-2 rounded-xl text-xs font-semibold border transition-all ${maxHops === h ? (h === 1 ? 'bg-emerald-600 text-white border-emerald-600' : h === 2 ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-violet-600 text-white border-violet-600') : 'bg-white text-slate-500 border-slate-200 hover:bg-slate-50'}`}>
                  {h === 1 ? '1 hop' : `≤ ${h}`}
                </button>
              ))}
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1.5">Min Overlap: <span className="text-indigo-600 font-bold">{minOverlap}%</span></label>
            <input type="range" min={10} max={60} step={5} value={minOverlap} onChange={e => setMinOverlap(Number(e.target.value))} className="w-full accent-indigo-600" />
            <div className="flex justify-between text-[10px] text-slate-400 mt-0.5"><span>10%</span><span>60%</span></div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-slate-600 mb-1.5">Filter by target</label>
            <div className="relative">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input type="text" value={targetFilter} onChange={e => setTargetFilter(e.target.value)} placeholder="e.g. Data Scientist"
                className="w-full pl-9 pr-3 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-xs font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:bg-white" />
            </div>
          </div>
        </div>
        <div className="flex items-center justify-between">
          <button onClick={() => source && fetchPaths(source)} disabled={!source || loading}
            className="px-5 py-2 bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white rounded-xl text-sm font-bold transition-all shadow-xs flex items-center gap-2">
            {loading ? 'Loading...' : 'Find Paths'}<ArrowRight className="w-3.5 h-3.5" />
          </button>
          {data && <span className="text-xs text-slate-500">{filtered.length} paths from <strong className="text-slate-800">{data.source_title}</strong></span>}
        </div>
      </div>

      {loading && <LoadingSpinner message="Running BFS knowledge graph analysis across career nodes..." />}
      {error && <ErrorMessage message={error} onRetry={() => source && fetchPaths(source)} />}

      {!loading && !error && data && (
        <div className="space-y-6">
          {filtered.length === 0 ? (
            <div className="text-center py-16 text-slate-400 text-sm">No paths found. Try reducing minimum overlap or increasing max hops.</div>
          ) : (
            [1, 2, 3].map(hops => {
              const group = groups[hops];
              if (!group || group.length === 0) return null;
              const c = hopColors(hops);
              return (
                <div key={hops} className="space-y-3">
                  <div className="flex items-center gap-2">
                    <span className={`text-xs font-extrabold uppercase tracking-wider px-3 py-1 rounded-full text-white ${c.label}`}>{hops}-Hop Paths ({group.length})</span>
                    <div className="flex-1 h-px bg-slate-200" />
                  </div>
                  {group.map(path => <PathRow key={path.path_id} path={path} selectedKey={selKey} onEdgeClick={handleEdgeClick} />)}
                </div>
              );
            })
          )}
          {selEdge && <EdgeDetailPanel edge={selEdge.edge} hops={selEdge.hops} onClose={() => { setSelKey(null); setSelEdge(null); }} />}
        </div>
      )}

      {!loading && (
        <div className="flex items-start gap-3 p-4 bg-slate-50 border border-slate-200 rounded-2xl text-xs text-slate-500">
          <Info className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
          <p className="leading-relaxed">
            <strong className="text-slate-700">How it works:</strong> BFS on the career knowledge graph. Edge weight = Jaccard similarity between skill sets.
            Transfer % = proportion of destination role skills already in source role.
            <span className="text-emerald-700 font-semibold"> Emerald = 1-hop</span>,
            <span className="text-indigo-700 font-semibold"> Indigo = 2-hop</span>,
            <span className="text-violet-700 font-semibold"> Violet = 3-hop</span>.
          </p>
        </div>
      )}
    </div>
  );
}
