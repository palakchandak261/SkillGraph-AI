/**
 * IndiaSalaryWidget — INR salary benchmark display for Indian job market.
 *
 * Shows estimated salary ranges in LPA (Lakhs Per Annum) with:
 * - Clear source attribution (AmbitionBox, Glassdoor India, etc.)
 * - Explicit "estimated" labeling
 * - Experience level selector
 * - City-based cost-of-living adjustment
 *
 * This widget never displays fake data — only public survey benchmarks
 * with full disclosure of their estimated nature.
 */
import { useState, useEffect } from 'react';
import { IndianRupee, TrendingUp, Info, Building2, MapPin } from 'lucide-react';
import { getIndiaSalaryBenchmark } from '../services/api';
import type { IndiaSalaryBenchmark, IndiaExperienceLevel } from '../types';

interface IndiaSalaryWidgetProps {
  careerTitle: string;
  initialCity?: string;
  compact?: boolean;
}

const EXP_LEVELS: { value: IndiaExperienceLevel; label: string }[] = [
  { value: 'fresher_0_1', label: 'Fresher (0–1 yr)' },
  { value: 'junior_1_3', label: 'Junior (1–3 yrs)' },
  { value: 'mid_3_6', label: 'Mid-Level (3–6 yrs)' },
  { value: 'senior_6_10', label: 'Senior (6–10 yrs)' },
  { value: 'lead_10_plus', label: 'Lead (10+ yrs)' },
];

const INDIA_CITIES = [
  'Pan-India',
  'Bengaluru',
  'Mumbai',
  'Delhi NCR',
  'Hyderabad',
  'Pune',
  'Chennai',
  'Kolkata',
  'Ahmedabad',
  'Kochi',
  'Remote / Work from Home',
];

export default function IndiaSalaryWidget({
  careerTitle,
  initialCity = '',
  compact = false,
}: IndiaSalaryWidgetProps) {
  const [expLevel, setExpLevel] = useState<IndiaExperienceLevel>('junior_1_3');
  const [city, setCity] = useState<string>(initialCity || 'Pan-India');
  const [data, setData] = useState<IndiaSalaryBenchmark | null>(null);
  const [loading, setLoading] = useState(false);
  const [showDisclaimer, setShowDisclaimer] = useState(false);

  useEffect(() => {
    if (!careerTitle) return;
    setLoading(true);
    getIndiaSalaryBenchmark({
      career_title: careerTitle,
      experience_level: expLevel,
      city: city !== 'Pan-India' ? city : undefined,
    })
      .then((res) => setData(res.data))
      .catch(() => setData(null))
      .finally(() => setLoading(false));
  }, [careerTitle, expLevel, city]);

  if (compact && data) {
    return (
      <div className="flex items-center gap-2 text-xs">
        <IndianRupee className="w-3.5 h-3.5 text-green-600 shrink-0" />
        <span className="font-bold text-slate-800">{data.formatted_range}</span>
        <span className="text-slate-400 text-[11px]">
          ({EXP_LEVELS.find((e) => e.value === expLevel)?.label})
        </span>
        <span className="text-[10px] text-amber-600 bg-amber-50 px-1.5 py-0.5 rounded border border-amber-100">
          Est. · Survey
        </span>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-green-50 rounded-xl flex items-center justify-center">
            <IndianRupee className="w-4 h-4 text-green-600" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-slate-800">India Salary Benchmark</h3>
            <p className="text-[11px] text-slate-400">In INR · Based on public surveys</p>
          </div>
        </div>
        <button
          onClick={() => setShowDisclaimer(!showDisclaimer)}
          className="p-1.5 rounded-lg hover:bg-slate-100 text-slate-400 hover:text-slate-600 transition-colors cursor-pointer"
          title="About this data"
          aria-label="About salary benchmark data"
        >
          <Info className="w-4 h-4" />
        </button>
      </div>

      {/* Disclaimer */}
      {showDisclaimer && data && (
        <div className="mb-4 p-3 bg-amber-50 border border-amber-200 rounded-xl text-xs text-amber-800">
          <p className="font-semibold mb-1">⚠️ Estimated Data — Not Live Job Postings</p>
          <p>{data.disclaimer}</p>
          <p className="mt-1 opacity-70">Source: {data.data_source} · Last updated: {data.last_updated}</p>
        </div>
      )}

      {/* Controls */}
      <div className="grid grid-cols-2 gap-3 mb-4">
        <div>
          <label className="text-[11px] font-semibold text-slate-500 uppercase tracking-wide mb-1 flex items-center gap-1">
            <TrendingUp className="w-3 h-3" /> Experience
          </label>
          <select
            value={expLevel}
            onChange={(e) => setExpLevel(e.target.value as IndiaExperienceLevel)}
            className="w-full text-xs border border-slate-200 rounded-xl px-3 py-2 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-green-500 focus:bg-white transition-all"
            aria-label="Select experience level"
          >
            {EXP_LEVELS.map((lvl) => (
              <option key={lvl.value} value={lvl.value}>
                {lvl.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-[11px] font-semibold text-slate-500 uppercase tracking-wide mb-1 flex items-center gap-1">
            <MapPin className="w-3 h-3" /> City
          </label>
          <select
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="w-full text-xs border border-slate-200 rounded-xl px-3 py-2 bg-slate-50 focus:outline-none focus:ring-2 focus:ring-green-500 focus:bg-white transition-all"
            aria-label="Select Indian city"
          >
            {INDIA_CITIES.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Salary Display */}
      {loading ? (
        <div className="h-20 flex items-center justify-center">
          <div className="w-5 h-5 border-2 border-green-500 border-t-transparent rounded-full animate-spin" />
        </div>
      ) : data ? (
        <div className="space-y-3">
          {/* Main range */}
          <div className="bg-gradient-to-r from-green-50 to-emerald-50 rounded-xl p-4 border border-green-100">
            <div className="text-center">
              <div className="flex items-center justify-center gap-1 mb-1">
                <span className="text-xs text-green-700 font-semibold">Typical Range</span>
                <span className="text-[10px] bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded font-bold border border-amber-200">
                  ESTIMATED
                </span>
              </div>
              <p className="text-2xl font-black text-slate-800">
                {data.formatted_range}
              </p>
              <p className="text-xs text-slate-500 mt-0.5">per annum</p>
            </div>
          </div>

          {/* Median */}
          <div className="flex items-center justify-between p-3 bg-slate-50 rounded-xl border border-slate-100">
            <div className="text-xs text-slate-600">
              <span className="font-semibold">Median salary:</span> {data.formatted_median}/yr
            </div>
            {data.city_adjustment_applied && (
              <span className="text-[10px] text-blue-700 bg-blue-50 px-2 py-0.5 rounded border border-blue-100">
                {city} adjusted
              </span>
            )}
          </div>

          {/* Source */}
          <div className="flex items-start gap-2 text-[11px] text-slate-400">
            <Building2 className="w-3 h-3 shrink-0 mt-0.5" />
            <span>
              Survey source: {data.data_source}. Medians from crowdsourced data.
              Actual offers depend on company tier and negotiation.
            </span>
          </div>
        </div>
      ) : (
        <div className="text-center py-6 text-xs text-slate-400">
          Salary data unavailable for this role
        </div>
      )}
    </div>
  );
}
