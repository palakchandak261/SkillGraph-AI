/**
 * DataCoverageBanner — Transparent data coverage indicator for Indian market features.
 *
 * This component is shown when live Indian job APIs are not configured.
 * It clearly explains what data is real vs. estimated, and how to enable live data.
 * This is a core transparency requirement: never pretend data is real when it isn't.
 */
import { useState, useEffect } from 'react';
import { AlertTriangle, Info, ChevronDown, ChevronUp, ExternalLink, X, Database } from 'lucide-react';
import { getIndiaDataCoverage } from '../services/api';
import type { IndiaDataCoverageStatus, IndiaCoverageNotice } from '../types';

interface DataCoverageBannerProps {
  /** If true, always show even if APIs are configured */
  forceShow?: boolean;
  /** Compact mode — single line with expandable detail */
  compact?: boolean;
}

export default function DataCoverageBanner({ forceShow = false, compact = false }: DataCoverageBannerProps) {
  const [status, setStatus] = useState<IndiaDataCoverageStatus | null>(null);
  const [expanded, setExpanded] = useState(false);
  const [dismissed, setDismissed] = useState(false);

  useEffect(() => {
    getIndiaDataCoverage()
      .then((res) => setStatus(res.data))
      .catch(() => {
        // If the endpoint fails, show a default coverage warning
        setStatus({
          india_market_mode: true,
          live_india_data_available: false,
          adzuna_india_configured: false,
          jsearch_configured: false,
          baseline_dataset: {
            name: 'LinkedIn/Kaggle Job Postings Sample',
            geographic_focus: 'Primarily US-based postings',
            india_specific: false,
            posting_count: 1000,
            date_range: 'Oct 2023 – Jan 2024',
            note: 'This dataset was not originally sourced from Indian job boards.',
          },
          salary_benchmark_source: {
            source: 'AmbitionBox India 2024, Glassdoor India 2024',
            methodology: 'Median figures from crowdsourced salary surveys',
            limitations: 'Figures represent industry medians. Actual offers vary.',
            last_updated: 'January 2024',
          },
          coverage_notices: [
            {
              type: 'warning',
              title: 'No Live Indian Job API Configured',
              message:
                'INR salaries shown are from public salary surveys, not live job postings. Configure Adzuna India API for real Indian jobs.',
            },
          ],
          show_banner: true,
        });
      });
  }, []);

  if (!status) return null;
  if (!forceShow && !status.show_banner) return null;
  if (dismissed) return null;

  const hasWarning = status.coverage_notices.some((n) => n.type === 'warning');

  if (compact) {
    return (
      <div
        className={`flex items-center gap-2 px-3 py-2 rounded-xl text-xs border ${
          hasWarning
            ? 'bg-amber-50 border-amber-200 text-amber-800'
            : 'bg-blue-50 border-blue-200 text-blue-800'
        }`}
      >
        <Info className="w-3.5 h-3.5 shrink-0" />
        <span className="font-medium">
          {hasWarning
            ? 'Using survey-based estimates — no live Indian API configured'
            : 'Live Indian job data active'}
        </span>
        <button
          onClick={() => setExpanded(!expanded)}
          className="ml-auto flex items-center gap-1 hover:underline opacity-70 cursor-pointer"
        >
          Details {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
        </button>
      </div>
    );
  }

  return (
    <div
      className={`rounded-2xl border p-4 relative ${
        hasWarning
          ? 'bg-amber-50 border-amber-200'
          : 'bg-blue-50 border-blue-200'
      }`}
      role="alert"
      aria-label="Data Coverage Notice"
    >
      {/* Dismiss */}
      <button
        onClick={() => setDismissed(true)}
        className="absolute top-3 right-3 p-1 rounded-lg hover:bg-black/5 text-slate-400 hover:text-slate-600 transition-colors cursor-pointer"
        aria-label="Dismiss data coverage notice"
      >
        <X className="w-4 h-4" />
      </button>

      {/* Header */}
      <div className="flex items-start gap-3 pr-6">
        <div
          className={`p-2 rounded-xl shrink-0 ${
            hasWarning ? 'bg-amber-100 text-amber-700' : 'bg-blue-100 text-blue-700'
          }`}
        >
          {hasWarning ? <AlertTriangle className="w-4 h-4" /> : <Database className="w-4 h-4" />}
        </div>

        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between gap-2">
            <h3
              className={`text-sm font-bold ${
                hasWarning ? 'text-amber-900' : 'text-blue-900'
              }`}
            >
              {hasWarning ? 'Data Coverage Notice — Indian Market Features' : 'Data Sources Active'}
            </h3>
          </div>

          {/* Primary notice */}
          {status.coverage_notices.slice(0, 1).map((notice, i) => (
            <p
              key={i}
              className={`text-xs mt-1 leading-relaxed ${
                hasWarning ? 'text-amber-800' : 'text-blue-800'
              }`}
            >
              {notice.message}
            </p>
          ))}

          {/* Toggle for full details */}
          <button
            onClick={() => setExpanded(!expanded)}
            className={`mt-2 text-xs font-semibold flex items-center gap-1 hover:underline cursor-pointer ${
              hasWarning ? 'text-amber-700' : 'text-blue-700'
            }`}
          >
            {expanded ? 'Hide details' : 'See all coverage details'}
            {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Expanded details */}
      {expanded && (
        <div className="mt-4 space-y-3 border-t border-black/10 pt-4">
          {/* All coverage notices */}
          {status.coverage_notices.map((notice, i) => (
            <CoverageNoticeItem key={i} notice={notice} />
          ))}

          {/* Dataset info */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-2">
            <div className="bg-white/70 rounded-xl p-3 border border-black/5">
              <p className="text-xs font-bold text-slate-700 mb-1">📦 Ingested Dataset</p>
              <p className="text-xs text-slate-600">{status.baseline_dataset.name}</p>
              <p className="text-xs text-slate-500 mt-0.5">
                {status.baseline_dataset.posting_count.toLocaleString()} postings · {status.baseline_dataset.date_range}
              </p>
              <p className="text-xs text-slate-500 mt-0.5 italic">{status.baseline_dataset.note}</p>
            </div>

            <div className="bg-white/70 rounded-xl p-3 border border-black/5">
              <p className="text-xs font-bold text-slate-700 mb-1">₹ INR Salary Data</p>
              <p className="text-xs text-slate-600">{status.salary_benchmark_source.source}</p>
              <p className="text-xs text-slate-500 mt-0.5 italic">
                {status.salary_benchmark_source.limitations}
              </p>
            </div>
          </div>

          {/* API setup instructions if not configured */}
          {!status.live_india_data_available && (
            <div className="bg-white/70 rounded-xl p-3 border border-amber-100">
              <p className="text-xs font-bold text-slate-700 mb-2">
                🚀 Enable Live Indian Job Data
              </p>
              <div className="space-y-1.5">
                <div className="flex items-start gap-2">
                  <span className="text-xs font-mono bg-amber-100 px-1.5 py-0.5 rounded text-amber-800 shrink-0">
                    {status.adzuna_india_configured ? '✓' : '○'}
                  </span>
                  <div>
                    <p className="text-xs font-semibold text-slate-700">
                      Adzuna India API {status.adzuna_india_configured ? '(Configured)' : '(Not configured)'}
                    </p>
                    <p className="text-xs text-slate-500">
                      Provides live Indian jobs with INR salaries. Register free at{' '}
                      <a
                        href="https://developer.adzuna.com"
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-blue-600 hover:underline inline-flex items-center gap-0.5"
                      >
                        developer.adzuna.com <ExternalLink className="w-3 h-3" />
                      </a>{' '}
                      and add <code className="bg-slate-100 px-1 rounded text-[10px]">ADZUNA_APP_ID</code> +{' '}
                      <code className="bg-slate-100 px-1 rounded text-[10px]">ADZUNA_APP_KEY</code> to <code className="bg-slate-100 px-1 rounded text-[10px]">.env</code>
                    </p>
                  </div>
                </div>

                <div className="flex items-start gap-2">
                  <span className="text-xs font-mono bg-amber-100 px-1.5 py-0.5 rounded text-amber-800 shrink-0">
                    {status.jsearch_configured ? '✓' : '○'}
                  </span>
                  <div>
                    <p className="text-xs font-semibold text-slate-700">
                      JSearch via RapidAPI {status.jsearch_configured ? '(Configured)' : '(Not configured)'}
                    </p>
                    <p className="text-xs text-slate-500">
                      Aggregates Google Jobs India. Add{' '}
                      <code className="bg-slate-100 px-1 rounded text-[10px]">RAPIDAPI_KEY</code> to <code className="bg-slate-100 px-1 rounded text-[10px]">.env</code>
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function CoverageNoticeItem({ notice }: { notice: IndiaCoverageNotice }) {
  const styles = {
    warning: 'bg-amber-100/60 border-amber-200 text-amber-900',
    info: 'bg-blue-50/60 border-blue-200 text-blue-900',
    error: 'bg-red-50/60 border-red-200 text-red-900',
  };

  const icons = {
    warning: <AlertTriangle className="w-3.5 h-3.5 shrink-0 text-amber-600" />,
    info: <Info className="w-3.5 h-3.5 shrink-0 text-blue-600" />,
    error: <AlertTriangle className="w-3.5 h-3.5 shrink-0 text-red-600" />,
  };

  return (
    <div className={`rounded-xl p-3 border text-xs ${styles[notice.type]}`}>
      <div className="flex items-center gap-2 font-bold mb-0.5">
        {icons[notice.type]}
        {notice.title}
      </div>
      <p className="opacity-90">{notice.message}</p>
      {notice.source && (
        <p className="mt-1 opacity-70 text-[11px]">Source: {notice.source}</p>
      )}
      {notice.action && (
        <p className="mt-1 font-semibold text-[11px]">→ {notice.action}</p>
      )}
    </div>
  );
}
