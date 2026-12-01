/**
 * IndiaJobsPage — Live Indian Job Search
 *
 * Fetches real Indian job postings from configured APIs (Adzuna India, JSearch).
 * When no API is configured, shows an honest "no data available" state with
 * setup instructions — never shows fake/hardcoded job listings.
 */
import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search,
  MapPin,
  Briefcase,
  ExternalLink,
  IndianRupee,
  Calendar,
  Building2,
  AlertTriangle,
  RefreshCw,
  Filter,
  Info,
  Sparkles,
  ArrowRight,
  Database,
} from 'lucide-react';
import { getIndiaLiveJobs, getIndiaCities } from '../services/api';
import type { IndiaLiveJob, IndiaLiveJobsResponse, IndiaCity } from '../types';
import { useStudent } from '../context/StudentContext';
import DataCoverageBanner from '../components/DataCoverageBanner';
import LoadingSpinner from '../components/LoadingSpinner';

const EXPERIENCE_OPTIONS = [
  { value: '', label: 'Any Experience' },
  { value: 'fresher_0_1', label: 'Fresher (0–1 yr)' },
  { value: 'junior_1_3', label: 'Junior (1–3 yrs)' },
  { value: 'mid_3_6', label: 'Mid-Level (3–6 yrs)' },
  { value: 'senior_6_10', label: 'Senior (6–10 yrs)' },
  { value: 'lead_10_plus', label: 'Lead / Principal (10+ yrs)' },
];

const POPULAR_SEARCHES = [
  'Software Engineer',
  'Data Scientist',
  'Full Stack Developer',
  'DevOps Engineer',
  'Product Manager',
  'React Developer',
  'Python Developer',
  'Machine Learning Engineer',
];

export default function IndiaJobsPage() {
  const navigate = useNavigate();
  const { studentSkills, targetCareer } = useStudent();

  const [query, setQuery] = useState('');
  const [location, setLocation] = useState('');
  const [expLevel, setExpLevel] = useState('');
  const [cities, setCities] = useState<IndiaCity[]>([]);
  const [result, setResult] = useState<IndiaLiveJobsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [hasSearched, setHasSearched] = useState(false);

  useEffect(() => {
    getIndiaCities()
      .then((res) => setCities(res.data))
      .catch(() => setCities([]));
  }, []);

  // Auto-populate from student context
  useEffect(() => {
    if (targetCareer && !query) {
      setQuery(targetCareer.title);
    }
  }, [targetCareer]);

  const handleSearch = useCallback(
    async (searchQuery?: string, searchLocation?: string) => {
      const q = searchQuery ?? query;
      if (!q.trim()) return;

      setLoading(true);
      setHasSearched(true);
      try {
        const res = await getIndiaLiveJobs({
          query: q.trim(),
          location: searchLocation ?? location,
          experience_level: expLevel,
          limit: 15,
        });
        setResult(res.data);
      } catch (err: any) {
        setResult({
          results: [],
          total: 0,
          source: 'Error',
          data_available: false,
          message: err?.response?.data?.detail || err.message || 'Search failed',
        });
      } finally {
        setLoading(false);
      }
    },
    [query, location, expLevel]
  );

  const handleQuickSearch = (term: string) => {
    setQuery(term);
    handleSearch(term);
  };

  return (
    <div className="space-y-6 max-w-5xl mx-auto pb-12">
      {/* Hero */}
      <div className="bg-gradient-to-br from-orange-950 via-orange-900 to-slate-900 rounded-3xl p-8 text-white relative overflow-hidden shadow-2xl">
        <div className="absolute inset-0 opacity-10 pointer-events-none"
          style={{ backgroundImage: 'radial-gradient(circle at 70% 50%, #f97316 0%, transparent 60%)' }}
        />
        <div className="relative z-10">
          <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-orange-500/20 border border-orange-400/30 text-orange-200 text-xs font-semibold mb-4">
            <Sparkles className="w-3.5 h-3.5" />
            India Job Search — Live Data Required
          </div>
          <h1 className="text-3xl font-extrabold mb-2">
            🇮🇳 Indian Job Listings
          </h1>
          <p className="text-orange-100 text-sm max-w-2xl leading-relaxed">
            Search for real Indian job postings when Adzuna India or JSearch APIs are configured.
            Without API keys, this feature shows an honest "no data" state rather than fake listings.
          </p>
        </div>
      </div>

      {/* Data Coverage Banner — always shown on this page */}
      <DataCoverageBanner forceShow compact={false} />

      {/* Search Form */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-xs">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          {/* Job title */}
          <div className="md:col-span-5 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              placeholder="Job title (e.g. Software Engineer, Data Scientist)..."
              className="w-full pl-10 pr-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-orange-500 focus:bg-white transition-all"
            />
          </div>

          {/* Location */}
          <div className="md:col-span-3 relative">
            <MapPin className="w-4 h-4 text-slate-400 absolute left-3.5 top-3.5" />
            <select
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="w-full pl-10 pr-4 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 focus:bg-white transition-all appearance-none cursor-pointer"
            >
              <option value="">All Cities</option>
              {cities.map((c) => (
                <option key={c.name} value={c.name}>
                  {c.name}
                </option>
              ))}
            </select>
          </div>

          {/* Experience */}
          <div className="md:col-span-2">
            <select
              value={expLevel}
              onChange={(e) => setExpLevel(e.target.value)}
              className="w-full px-3 py-3 bg-slate-50 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-orange-500 focus:bg-white transition-all cursor-pointer"
            >
              {EXPERIENCE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          {/* Search button */}
          <div className="md:col-span-2 flex gap-2">
            <button
              onClick={() => handleSearch()}
              disabled={loading || !query.trim()}
              className="flex-1 py-3 bg-orange-600 hover:bg-orange-500 disabled:bg-slate-200 disabled:cursor-not-allowed text-white font-bold rounded-xl text-sm transition-colors flex items-center justify-center gap-2 cursor-pointer"
            >
              {loading ? (
                <RefreshCw className="w-4 h-4 animate-spin" />
              ) : (
                <>
                  <Search className="w-4 h-4" />
                  Search
                </>
              )}
            </button>
          </div>
        </div>

        {/* Quick search chips */}
        <div className="mt-3 flex flex-wrap gap-2">
          <span className="text-xs text-slate-400 mr-1 self-center">Quick:</span>
          {POPULAR_SEARCHES.map((term) => (
            <button
              key={term}
              onClick={() => handleQuickSearch(term)}
              className="text-xs px-3 py-1.5 bg-slate-50 hover:bg-orange-50 border border-slate-200 hover:border-orange-300 rounded-lg transition-all cursor-pointer text-slate-600 hover:text-orange-700"
            >
              {term}
            </button>
          ))}
        </div>
      </div>

      {/* Results */}
      {loading ? (
        <LoadingSpinner message="Searching Indian job listings..." />
      ) : hasSearched && result ? (
        result.data_available && result.results.length > 0 ? (
          <LiveJobResults result={result} />
        ) : (
          <NoDataState result={result} onNavigateToOpportunities={() => navigate('/opportunities')} />
        )
      ) : !hasSearched ? (
        <EmptySearchState onSearch={handleQuickSearch} />
      ) : null}
    </div>
  );
}

function LiveJobResults({ result }: { result: IndiaLiveJobsResponse }) {
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-base font-bold text-slate-800">
            {result.total.toLocaleString()} Job{result.total !== 1 ? 's' : ''} Found
          </h2>
          <p className="text-xs text-slate-400">
            Source: {result.source}
            {result.fetched_at && ` · Fetched ${new Date(result.fetched_at).toLocaleTimeString()}`}
          </p>
        </div>
        <span className="text-xs bg-green-100 text-green-700 border border-green-200 px-2.5 py-1 rounded-full font-semibold">
          ✓ Live Data
        </span>
      </div>

      <div className="space-y-3">
        {result.results.map((job) => (
          <JobCard key={job.id} job={job} />
        ))}
      </div>
    </div>
  );
}

function JobCard({ job }: { job: IndiaLiveJob }) {
  const timeAgo = job.posted_date
    ? new Date(job.posted_date).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
    : null;

  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-5 hover:shadow-md hover:border-orange-200 transition-all">
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 bg-orange-50 rounded-xl flex items-center justify-center shrink-0">
              <Briefcase className="w-5 h-5 text-orange-600" />
            </div>
            <div className="min-w-0">
              <h3 className="font-bold text-slate-800 text-sm leading-tight truncate">
                {job.title}
              </h3>
              <div className="flex items-center gap-2 mt-1">
                <span className="flex items-center gap-1 text-xs text-slate-600">
                  <Building2 className="w-3 h-3" />
                  {job.company || 'Company not disclosed'}
                </span>
                {job.location && (
                  <span className="flex items-center gap-1 text-xs text-slate-500">
                    <MapPin className="w-3 h-3" />
                    {job.location}
                  </span>
                )}
              </div>
            </div>
          </div>

          {/* Description snippet */}
          {job.description && (
            <p className="text-xs text-slate-500 mt-3 line-clamp-2 leading-relaxed ml-13">
              {job.description}
            </p>
          )}

          <div className="flex items-center gap-3 mt-3">
            {job.salary_inr && (
              <span className="flex items-center gap-1 text-xs font-semibold text-green-700 bg-green-50 px-2.5 py-1 rounded-lg border border-green-100">
                <IndianRupee className="w-3 h-3" />
                {job.salary_inr}
              </span>
            )}
            {timeAgo && (
              <span className="flex items-center gap-1 text-xs text-slate-400">
                <Calendar className="w-3 h-3" />
                {timeAgo}
              </span>
            )}
            <span className="text-[10px] text-slate-400 bg-slate-50 px-2 py-0.5 rounded border border-slate-100">
              {job.source}
            </span>
          </div>
        </div>

        {job.url && (
          <a
            href={job.url}
            target="_blank"
            rel="noopener noreferrer"
            className="shrink-0 flex items-center gap-1.5 px-4 py-2 bg-orange-600 hover:bg-orange-500 text-white text-xs font-bold rounded-xl transition-colors"
          >
            Apply
            <ExternalLink className="w-3 h-3" />
          </a>
        )}
      </div>
    </div>
  );
}

function NoDataState({
  result,
  onNavigateToOpportunities,
}: {
  result: IndiaLiveJobsResponse;
  onNavigateToOpportunities: () => void;
}) {
  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center shadow-xs">
      <div className="w-16 h-16 bg-amber-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
        <AlertTriangle className="w-8 h-8 text-amber-600" />
      </div>

      <h3 className="text-lg font-bold text-slate-800 mb-2">
        Live Indian Jobs Not Available
      </h3>

      {result.message && (
        <p className="text-sm text-slate-600 max-w-lg mx-auto leading-relaxed mb-4">
          {result.message}
        </p>
      )}

      {result.setup_instructions && (
        <div className="text-left bg-slate-50 rounded-xl p-4 border border-slate-200 max-w-lg mx-auto mb-6 space-y-3">
          <p className="text-xs font-bold text-slate-700 uppercase tracking-wide">
            To Enable Live Indian Jobs:
          </p>
          <div className="space-y-2">
            <div className="text-xs text-slate-600 p-2 bg-white rounded-lg border border-slate-100">
              <p className="font-semibold mb-0.5">Option 1 — Adzuna India (Free tier available)</p>
              <p>{result.setup_instructions.adzuna}</p>
            </div>
            <div className="text-xs text-slate-600 p-2 bg-white rounded-lg border border-slate-100">
              <p className="font-semibold mb-0.5">Option 2 — JSearch via RapidAPI</p>
              <p>{result.setup_instructions.jsearch}</p>
            </div>
          </div>
        </div>
      )}

      <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
        <button
          onClick={onNavigateToOpportunities}
          className="inline-flex items-center gap-2 px-5 py-2.5 bg-orange-600 hover:bg-orange-500 text-white font-bold rounded-xl text-sm transition-colors cursor-pointer"
        >
          <Database className="w-4 h-4" />
          Use Ingested Postings Instead
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>
      <p className="mt-4 text-xs text-slate-400">
        The Opportunity Matcher page uses 1,000 real ingested postings for skill-based matching.
      </p>
    </div>
  );
}

function EmptySearchState({ onSearch }: { onSearch: (term: string) => void }) {
  return (
    <div className="bg-white rounded-2xl border border-slate-200 p-8 text-center shadow-xs">
      <div className="w-16 h-16 bg-orange-50 rounded-2xl flex items-center justify-center mx-auto mb-4">
        <Search className="w-8 h-8 text-orange-500" />
      </div>
      <h3 className="text-base font-bold text-slate-800 mb-1">Search for Indian Jobs</h3>
      <p className="text-sm text-slate-500 max-w-sm mx-auto mb-4">
        Enter a job title above to search for real Indian job listings.
        Live results require API keys configured in .env.
      </p>
      <div className="flex flex-wrap gap-2 justify-center">
        {POPULAR_SEARCHES.slice(0, 4).map((term) => (
          <button
            key={term}
            onClick={() => onSearch(term)}
            className="text-xs px-3 py-2 bg-orange-50 hover:bg-orange-100 border border-orange-200 rounded-lg text-orange-700 font-medium transition-all cursor-pointer"
          >
            {term}
          </button>
        ))}
      </div>
      <div className="mt-6 p-3 bg-blue-50 rounded-xl border border-blue-100 text-xs text-blue-700 max-w-md mx-auto flex items-start gap-2">
        <Info className="w-4 h-4 shrink-0 mt-0.5" />
        <span>
          Without API keys, this page will show a "no data" state. This is intentional —
          we don't fabricate job listings. See the Data Coverage Banner above for setup instructions.
        </span>
      </div>
    </div>
  );
}
