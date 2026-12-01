/**
 * IndiaMarketPage — Indian Career Intelligence Hub
 *
 * Shows Indian job market overview, top careers for Indian students,
 * trending skills, sector context, and INR salary benchmarks.
 *
 * All survey-based data is clearly labeled as estimated with source attribution.
 * Real data (from O*NET taxonomy) is labeled as such.
 */
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  TrendingUp,
  MapPin,
  Building2,
  IndianRupee,
  Sparkles,
  ArrowRight,
  Users,
  BarChart2,
  Lightbulb,
  Info,
  ExternalLink,
  CheckCircle,
  Clock,
  Zap,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
  Cell,
} from 'recharts';
import {
  getIndiaMarketOverview,
  getIndiaTopCareers,
  getIndiaSalaryBenchmark,
} from '../services/api';
import type { IndiaMarketOverview, IndiaCareerContext, IndiaSalaryBenchmark, IndiaExperienceLevel } from '../types';
import DataCoverageBanner from '../components/DataCoverageBanner';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';

const EXP_OPTIONS: { value: IndiaExperienceLevel; label: string }[] = [
  { value: 'fresher_0_1', label: 'Fresher (0–1 yr)' },
  { value: 'junior_1_3', label: 'Junior (1–3 yrs)' },
  { value: 'mid_3_6', label: 'Mid-Level (3–6 yrs)' },
  { value: 'senior_6_10', label: 'Senior (6–10 yrs)' },
  { value: 'lead_10_plus', label: 'Lead (10+ yrs)' },
];

const DEMAND_COLORS: Record<string, string> = {
  'Surging': 'text-orange-700 bg-orange-50 border-orange-200',
  'Very High': 'text-emerald-700 bg-emerald-50 border-emerald-200',
  'High': 'text-blue-700 bg-blue-50 border-blue-200',
  'Growing': 'text-teal-700 bg-teal-50 border-teal-200',
  'Moderate-High': 'text-purple-700 bg-purple-50 border-purple-200',
  'Moderate': 'text-slate-700 bg-slate-50 border-slate-200',
};

export default function IndiaMarketPage() {
  const navigate = useNavigate();
  const [overview, setOverview] = useState<IndiaMarketOverview | null>(null);
  const [careers, setCareers] = useState<IndiaCareerContext[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Salary benchmark state
  const [selectedCareer, setSelectedCareer] = useState('Software Developer');
  const [expLevel, setExpLevel] = useState<IndiaExperienceLevel>('junior_1_3');
  const [selectedCity, setSelectedCity] = useState('Bengaluru');
  const [salaryData, setSalaryData] = useState<IndiaSalaryBenchmark | null>(null);
  const [salaryLoading, setSalaryLoading] = useState(false);

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const [overviewRes, careersRes] = await Promise.all([
          getIndiaMarketOverview(),
          getIndiaTopCareers(),
        ]);
        setOverview(overviewRes.data);
        setCareers(careersRes.data);
      } catch (err: any) {
        setError(err?.response?.data?.detail || err.message || 'Failed to load India market data');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  useEffect(() => {
    setSalaryLoading(true);
    getIndiaSalaryBenchmark({
      career_title: selectedCareer,
      experience_level: expLevel,
      city: selectedCity !== 'Pan-India' ? selectedCity : undefined,
    })
      .then((res) => setSalaryData(res.data))
      .catch(() => setSalaryData(null))
      .finally(() => setSalaryLoading(false));
  }, [selectedCareer, expLevel, selectedCity]);

  if (loading) return <LoadingSpinner message="Loading India market intelligence..." />;
  if (error || !overview) return <ErrorMessage message={error || 'Failed to load data'} onRetry={() => window.location.reload()} />;

  const topSkillsChart = overview.top_skills_from_postings.slice(0, 8).map((s) => ({
    name: s.skill_name.length > 16 ? s.skill_name.slice(0, 14) + '…' : s.skill_name,
    value: s.posting_count,
    full_name: s.skill_name,
  }));

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      {/* Hero */}
      <div className="bg-gradient-to-br from-orange-950 via-orange-900 to-slate-900 rounded-3xl p-8 lg:p-12 text-white relative overflow-hidden shadow-2xl">
        <div
          className="absolute inset-0 opacity-20 pointer-events-none"
          style={{ backgroundImage: 'radial-gradient(circle at 80% 20%, #f97316, transparent 60%)' }}
        />
        <div className="relative z-10 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-orange-500/20 border border-orange-400/30 text-orange-200 text-xs font-semibold mb-5">
            <Sparkles className="w-3.5 h-3.5" />
            India Career Intelligence Platform
          </div>
          <h1 className="text-3xl sm:text-4xl lg:text-5xl font-extrabold tracking-tight mb-3">
            🇮🇳 India Tech Job Market
          </h1>
          <p className="text-orange-100 text-sm sm:text-base leading-relaxed mb-6 max-w-2xl">
            Career intelligence built for Indian students and job seekers. Explore trending skills,
            INR salary benchmarks, top hiring companies, and India-specific career paths.
            All data sources are transparently disclosed.
          </p>

          <div className="flex flex-wrap gap-4 text-xs text-orange-200">
            <div className="flex items-center gap-1.5">
              <BarChart2 className="w-4 h-4 text-orange-400" />
              <span>{overview.market_overview.total_skills_in_taxonomy.toLocaleString()} Skills in Taxonomy</span>
            </div>
            <div className="flex items-center gap-1.5">
              <Building2 className="w-4 h-4 text-orange-400" />
              <span>{overview.market_overview.total_occupations.toLocaleString()} Occupation Profiles</span>
            </div>
            <div className="flex items-center gap-1.5">
              <Users className="w-4 h-4 text-orange-400" />
              <span>{overview.sector_snapshot.total_it_employees_india} in Indian IT</span>
            </div>
          </div>
        </div>
      </div>

      {/* Data Coverage Banner — always shown */}
      <DataCoverageBanner />

      {/* Stats Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            label: 'IT Employees in India',
            value: overview.sector_snapshot.total_it_employees_india,
            source: overview.sector_snapshot.source,
            icon: Users,
            color: 'text-orange-600 bg-orange-50',
            estimated: true,
          },
          {
            label: 'Top Hiring Cities',
            value: overview.sector_snapshot.top_hiring_cities.slice(0, 3).join(', '),
            source: 'NASSCOM 2024',
            icon: MapPin,
            color: 'text-blue-600 bg-blue-50',
            estimated: true,
          },
          {
            label: 'Skills in Taxonomy',
            value: overview.market_overview.total_skills_in_taxonomy.toLocaleString(),
            source: 'O*NET 31.0 (Real)',
            icon: Sparkles,
            color: 'text-teal-600 bg-teal-50',
            estimated: false,
          },
          {
            label: 'Occupation Profiles',
            value: overview.market_overview.total_occupations.toLocaleString(),
            source: 'O*NET 31.0 (Real)',
            icon: Lightbulb,
            color: 'text-purple-600 bg-purple-50',
            estimated: false,
          },
        ].map((stat, i) => (
          <div key={i} className="bg-white rounded-2xl border border-slate-200 p-4 shadow-xs">
            <div className={`w-9 h-9 rounded-xl flex items-center justify-center mb-3 ${stat.color}`}>
              <stat.icon className="w-4 h-4" />
            </div>
            <p className="text-xs text-slate-500 font-medium">{stat.label}</p>
            <p className="text-lg font-black text-slate-800 mt-0.5 truncate">{stat.value}</p>
            <div className="flex items-center gap-1 mt-1">
              <p className="text-[10px] text-slate-400">{stat.source}</p>
              {stat.estimated && (
                <span className="text-[9px] bg-amber-100 text-amber-700 px-1 rounded">Est.</span>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Top Skills Chart + Trending */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Real Data Chart */}
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-xs">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
                <BarChart2 className="w-4 h-4 text-orange-600" />
                Top Skills from Job Postings
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                From O*NET taxonomy + ingested postings ·{' '}
                <span className="text-green-600 font-semibold">Real data</span>
              </p>
            </div>
            <span className="text-[10px] bg-green-100 text-green-700 px-2 py-1 rounded-full border border-green-200 font-semibold">
              ✓ O*NET Data
            </span>
          </div>

          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={topSkillsChart} layout="vertical" margin={{ left: 10, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#f1f5f9" />
                <XAxis type="number" tick={{ fontSize: 11, fill: '#94a3b8' }} />
                <YAxis
                  dataKey="name"
                  type="category"
                  tick={{ fontSize: 10, fill: '#475569', fontWeight: 600 }}
                  width={80}
                />
                <Tooltip
                  formatter={(val: any, _: any, props: any) => [
                    `${val} postings`,
                    props.payload?.full_name || 'Skill',
                  ]}
                  contentStyle={{
                    backgroundColor: '#1e293b',
                    borderColor: '#334155',
                    borderRadius: '12px',
                    color: '#fff',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="value" radius={[0, 6, 6, 0]}>
                  {topSkillsChart.map((_, idx) => (
                    <Cell key={idx} fill={idx < 3 ? '#ea580c' : '#fdba74'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Trending Skills (Survey-Based) */}
        <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-xs">
          <div className="flex items-start justify-between mb-4">
            <div>
              <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
                <Zap className="w-4 h-4 text-amber-500" />
                Trending in Indian IT
              </h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Industry reports ·{' '}
                <span className="text-amber-600 font-semibold">Survey-based estimates</span>
              </p>
            </div>
            <span className="text-[10px] bg-amber-100 text-amber-700 px-2 py-1 rounded-full border border-amber-200 font-semibold">
              ~ Estimated
            </span>
          </div>

          <div className="space-y-2">
            {overview.india_trending_skills.map((item, i) => (
              <div
                key={i}
                className="flex items-center justify-between p-2.5 bg-slate-50 rounded-xl border border-slate-100"
              >
                <div>
                  <span className="text-xs font-semibold text-slate-800">{item.skill}</span>
                  <p className="text-[10px] text-slate-400 mt-0.5">{item.source}</p>
                </div>
                <span className="text-xs font-bold text-slate-700 ml-2">{item.trend}</span>
              </div>
            ))}
          </div>

          <p className="mt-3 text-[10px] text-slate-400 italic">
            Trends sourced from NASSCOM, LinkedIn India, and Analytics India Magazine reports.
            Not derived from live job postings.
          </p>
        </div>
      </div>

      {/* INR Salary Benchmark Tool */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-xs">
        <div className="flex items-start justify-between mb-5">
          <div>
            <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
              <IndianRupee className="w-4 h-4 text-green-600" />
              INR Salary Benchmark Tool
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Survey-based estimates from AmbitionBox, Glassdoor India, LinkedIn India 2024.
              <span className="ml-1 text-amber-600 font-semibold">Not from live postings.</span>
            </p>
          </div>
          <span className="text-[10px] bg-amber-100 text-amber-700 px-2 py-1 rounded-full border border-amber-200 font-semibold">
            ~ Survey Data
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-5">
          <div>
            <label className="text-xs font-semibold text-slate-500 uppercase mb-1 block">Role</label>
            <select
              value={selectedCareer}
              onChange={(e) => setSelectedCareer(e.target.value)}
              className="w-full px-3 py-2.5 text-sm border border-slate-200 rounded-xl bg-slate-50 focus:outline-none focus:ring-2 focus:ring-green-500 focus:bg-white transition-all cursor-pointer"
            >
              {careers.slice(0, 8).map((c) => (
                <option key={c.title} value={c.title}>{c.title}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-500 uppercase mb-1 block">Experience</label>
            <select
              value={expLevel}
              onChange={(e) => setExpLevel(e.target.value as IndiaExperienceLevel)}
              className="w-full px-3 py-2.5 text-sm border border-slate-200 rounded-xl bg-slate-50 focus:outline-none focus:ring-2 focus:ring-green-500 focus:bg-white transition-all cursor-pointer"
            >
              {EXP_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-semibold text-slate-500 uppercase mb-1 block">City</label>
            <select
              value={selectedCity}
              onChange={(e) => setSelectedCity(e.target.value)}
              className="w-full px-3 py-2.5 text-sm border border-slate-200 rounded-xl bg-slate-50 focus:outline-none focus:ring-2 focus:ring-green-500 focus:bg-white transition-all cursor-pointer"
            >
              {['Pan-India', 'Bengaluru', 'Mumbai', 'Delhi NCR', 'Hyderabad', 'Pune', 'Chennai'].map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
        </div>

        {salaryLoading ? (
          <div className="h-20 flex items-center justify-center">
            <div className="w-5 h-5 border-2 border-green-500 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : salaryData ? (
          <div className="bg-gradient-to-r from-green-50 to-emerald-50 rounded-2xl p-5 border border-green-100">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
              <div className="md:col-span-2">
                <div className="flex items-center gap-2 mb-1">
                  <p className="text-sm font-bold text-slate-700">
                    {salaryData.career_title} · {EXP_OPTIONS.find(e => e.value === expLevel)?.label}
                    {selectedCity !== 'Pan-India' && ` · ${selectedCity}`}
                  </p>
                  <span className="text-[10px] bg-amber-100 text-amber-700 px-1.5 py-0.5 rounded font-bold border border-amber-200">
                    ESTIMATED
                  </span>
                </div>
                <p className="text-3xl font-black text-slate-800">
                  {salaryData.formatted_range}
                  <span className="text-sm font-normal text-slate-500 ml-2">per annum</span>
                </p>
                <p className="text-xs text-slate-500 mt-1">
                  Median: <strong className="text-slate-700">{salaryData.formatted_median}</strong>
                  {salaryData.city_adjustment_applied && (
                    <span className="ml-2 text-blue-600">(city-adjusted)</span>
                  )}
                </p>
              </div>
              <div className="text-xs text-slate-500 leading-relaxed border-l border-green-200 pl-4">
                <p className="font-semibold text-slate-700 mb-1">Source</p>
                <p>{salaryData.data_source}</p>
                <p className="mt-1 italic text-[11px]">{salaryData.disclaimer}</p>
              </div>
            </div>
          </div>
        ) : (
          <div className="text-center py-6 text-sm text-slate-400">Salary data unavailable</div>
        )}
      </div>

      {/* Top India Careers Grid */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-bold text-slate-800">Top Careers for Indian Job Seekers</h2>
            <p className="text-xs text-slate-400 mt-0.5">
              Based on NASSCOM, LinkedIn India, Naukri.com reports 2024 ·{' '}
              <span className="text-amber-600 font-semibold">Survey-based estimates</span>
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {careers.map((career, i) => (
            <IndiaCareerCard key={i} career={career} onExplore={() => navigate('/careers')} />
          ))}
        </div>
      </div>

      {/* Fastest Growing Roles */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-xs">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-base font-bold text-slate-800 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-teal-600" />
              Fastest Growing Roles in India
            </h2>
            <p className="text-xs text-slate-400">
              {overview.sector_snapshot.source} ·{' '}
              <span className="text-amber-600 font-semibold">Estimated</span>
            </p>
          </div>
        </div>

        <div className="space-y-2.5">
          {overview.sector_snapshot.fastest_growing_roles.map((role, i) => (
            <div
              key={i}
              className="flex items-center justify-between p-3 bg-teal-50/50 rounded-xl border border-teal-100"
            >
              <div>
                <p className="text-sm font-semibold text-slate-800">{role.role}</p>
                <p className="text-[11px] text-slate-400">{role.source}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm font-black text-teal-700">{role.growth}</span>
                <span className="text-[10px] text-amber-600 bg-amber-50 px-1.5 py-0.5 rounded">Est.</span>
              </div>
            </div>
          ))}
        </div>

        <p className="mt-3 text-[11px] text-slate-400 italic flex items-start gap-1.5">
          <Info className="w-3.5 h-3.5 shrink-0 mt-0.5" />
          Growth percentages are estimates from industry reports, not independently verified.
          Actual hiring trends may vary by company and region.
        </p>
      </div>

      {/* Top Hiring Cities */}
      <div className="bg-white rounded-3xl border border-slate-200 p-6 shadow-xs">
        <h2 className="text-base font-bold text-slate-800 mb-4 flex items-center gap-2">
          <MapPin className="w-4 h-4 text-orange-600" />
          Top Tech Hiring Cities in India
        </h2>
        <div className="flex flex-wrap gap-2">
          {overview.sector_snapshot.top_hiring_cities.map((city) => (
            <div
              key={city}
              className="flex items-center gap-2 px-4 py-2.5 bg-orange-50 border border-orange-100 rounded-xl text-sm font-semibold text-orange-900"
            >
              <MapPin className="w-3.5 h-3.5" />
              {city}
            </div>
          ))}
        </div>
        <p className="mt-3 text-xs text-slate-400">
          Source: NASSCOM Annual Report 2024. These cities concentrate the majority of
          India's tech employment and hiring activity.
        </p>
      </div>

      {/* Disclaimer */}
      <div className="bg-slate-50 rounded-2xl p-5 border border-slate-200 text-xs text-slate-600">
        <p className="font-bold text-slate-800 mb-1 flex items-center gap-2">
          <Info className="w-4 h-4 text-slate-500" />
          Data Transparency Notice
        </p>
        <p className="leading-relaxed">{overview.data_disclaimer}</p>
      </div>
    </div>
  );
}

function IndiaCareerCard({
  career,
  onExplore,
}: {
  career: IndiaCareerContext;
  onExplore: () => void;
}) {
  const demandStyle = DEMAND_COLORS[career.demand] || 'text-slate-700 bg-slate-50 border-slate-200';

  return (
    <div className="bg-white rounded-2xl border border-slate-200 hover:border-orange-200 hover:shadow-md transition-all p-5 group flex flex-col justify-between">
      <div>
        <div className="flex items-start justify-between gap-2 mb-3">
          <h3 className="font-bold text-slate-800 text-sm group-hover:text-orange-700 transition-colors leading-tight">
            {career.title}
          </h3>
          <span
            className={`text-[10px] font-bold px-2 py-0.5 rounded-full border shrink-0 ${demandStyle}`}
          >
            {career.demand}
          </span>
        </div>

        {/* Salary */}
        <div className="flex items-center gap-1.5 mb-3">
          <IndianRupee className="w-3.5 h-3.5 text-green-600" />
          <span className="text-sm font-black text-slate-800">{career.avg_package_lpa}</span>
          <span className="text-xs text-slate-400">LPA</span>
          <span className="text-[10px] text-amber-600 bg-amber-50 px-1 rounded ml-1">Est.</span>
        </div>

        {/* Key skills */}
        <div className="flex flex-wrap gap-1 mb-3">
          {career.key_skills.slice(0, 4).map((skill) => (
            <span
              key={skill}
              className="text-[10px] px-2 py-0.5 bg-slate-50 border border-slate-100 rounded text-slate-600 font-medium"
            >
              {skill}
            </span>
          ))}
        </div>

        {/* Top companies */}
        <p className="text-[11px] text-slate-400 truncate">
          🏢 {career.top_companies.slice(0, 3).join(' · ')}
        </p>
      </div>

      <div className="pt-3 mt-3 border-t border-slate-100 flex items-center justify-between">
        <span className="text-[10px] text-slate-400">{career.source}</span>
        <button
          onClick={onExplore}
          className="text-xs font-semibold text-orange-600 hover:text-orange-700 flex items-center gap-1 cursor-pointer hover:underline"
        >
          Explore
          <ArrowRight className="w-3 h-3" />
        </button>
      </div>
    </div>
  );
}
