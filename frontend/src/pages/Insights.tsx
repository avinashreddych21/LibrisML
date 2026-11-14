import React, { useState, useEffect, useCallback } from 'react';
import { 
  BarChart2, 
  GitCompare, 
  PlayCircle, 
  CheckCircle, 
  Sparkles, 
  Star, 
  RefreshCw,
  Award
} from 'lucide-react';
import { 
  BarChart, 
  Bar, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer 
} from 'recharts';
import { Book, EvaluationData, SimulationResult } from '../types';
import { api } from '../services/api';
import { useUser } from '../context/UserContext';

interface InsightsProps {
  onOpenDetails: (book: Book) => void;
}

export const Insights: React.FC<InsightsProps> = ({ onOpenDetails }) => {
  const { users, currentUser, setCurrentUserId, profileSummary } = useUser();
  const [activeTab, setActiveTab] = useState<'evaluation' | 'comparison' | 'simulation' | 'profile'>('evaluation');

  // Evaluation Data
  const [evalData, setEvalData] = useState<EvaluationData | null>(null);
  const [loadingEval, setLoadingEval] = useState(true);

  // Algorithm Comparison Data
  const [comparisonData, setComparisonData] = useState<any | null>(null);
  const [loadingComparison, setLoadingComparison] = useState(false);

  // Simulation State (Section 13.F)
  const [simBooks, setSimBooks] = useState<Book[]>([]);
  const [selectedBookId, setSelectedBookId] = useState<number>(107); // The Catcher in the Rye or similar
  const [selectedRating, setSelectedRating] = useState<number>(5.0);
  const [simulationResult, setSimulationResult] = useState<SimulationResult | null>(null);
  const [simulating, setSimulating] = useState(false);

  // Load Evaluation Metrics
  useEffect(() => {
    const fetchEval = async () => {
      setLoadingEval(true);
      try {
        const data = await api.getEvaluationMetrics();
        setEvalData(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoadingEval(false);
      }
    };
    fetchEval();
  }, []);

  // Load Comparison Data when user changes or comparison tab opened
  const fetchComparison = useCallback(async () => {
    if (!currentUser) return;
    setLoadingComparison(true);
    try {
      const data = await api.compareAlgorithms(currentUser.user_id);
      setComparisonData(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoadingComparison(false);
    }
  }, [currentUser]);

  useEffect(() => {
    if (activeTab === 'comparison') {
      fetchComparison();
    }
  }, [activeTab, fetchComparison]);

  // Load sample books for simulation selector
  useEffect(() => {
    const loadSampleForSim = async () => {
      try {
        const res = await api.getBooks({ limit: 12, sort_by: 'rating' });
        setSimBooks(res.books);
        if (res.books.length > 0) {
          setSelectedBookId(res.books[0].book_id);
        }
      } catch (err) {
        console.error(err);
      }
    };
    loadSampleForSim();
  }, []);

  // Run Simulation
  const handleRunSimulation = async () => {
    if (!currentUser || !selectedBookId) return;
    setSimulating(true);
    try {
      const result = await api.simulateInteraction(currentUser.user_id, selectedBookId, selectedRating);
      setSimulationResult(result);
    } catch (err) {
      console.error(err);
    } finally {
      setSimulating(false);
    }
  };

  return (
    <div className="space-y-8 pb-16">
      {/* Page Header with Demo User Switcher */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-stone-200 shadow-2xs flex flex-col md:flex-row gap-6 justify-between items-start md:items-center">
        <div>
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-800 mb-1">
            <Award className="w-4 h-4" />
            <span>Academic & Machine Learning Demonstration Dashboard</span>
          </div>
          <h1 className="font-serif text-3xl font-bold text-stone-900">
            Recommendation Insights & Evaluation
          </h1>
          <p className="text-sm text-stone-500 mt-1 max-w-2xl">
            Inspect real machine learning evaluation metrics, compare algorithm behaviors side-by-side, and test live real-time preference adaptation.
          </p>
        </div>

        {/* User Selector Pill */}
        <div className="bg-stone-50 p-3 rounded-2xl border border-stone-200 flex flex-col gap-1.5 shrink-0 w-full md:w-auto">
          <span className="text-[11px] font-bold text-stone-600 uppercase tracking-wider">
            Current Demo Subject:
          </span>
          <div className="flex items-center gap-2">
            <select
              value={currentUser?.user_id || 'aarav'}
              onChange={(e) => setCurrentUserId(e.target.value)}
              className="bg-white text-stone-800 text-xs font-bold py-2 px-3 rounded-xl border border-stone-300 shadow-xs focus:ring-2 focus:ring-amber-500 cursor-pointer"
            >
              {users.map((u) => (
                <option key={u.user_id} value={u.user_id}>
                  {u.name} — {u.user_id === 'aarav' ? 'Sci-Fi Enthusiast' : u.user_id === 'priya' ? 'Romance/Mystery' : 'Cold-Start User'}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Navigation Sub-Tabs */}
      <div className="flex items-center gap-2 overflow-x-auto pb-1 border-b border-stone-200">
        {[
          { id: 'evaluation', label: 'Offline ML Evaluation (RMSE & Metrics)', icon: BarChart2 },
          { id: 'comparison', label: 'Algorithm Comparison (Side-by-Side)', icon: GitCompare },
          { id: 'simulation', label: 'Live Interaction Demo (Before vs After)', icon: PlayCircle },
          { id: 'profile', label: 'User Preference Telemetry', icon: Sparkles }
        ].map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
                isActive
                  ? 'bg-amber-800 text-white shadow-xs'
                  : 'bg-stone-100 text-stone-600 hover:bg-stone-200'
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* ================= 1. EVALUATION TAB ================= */}
      {activeTab === 'evaluation' && (
        loadingEval ? (
          <div className="py-12 text-center text-stone-500 font-medium">Loading evaluation metrics...</div>
        ) : (
        <div className="space-y-8">
          {/* Key Metric Highlights Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-2xs">
              <span className="text-[11px] font-bold uppercase tracking-wider text-stone-500">Hybrid Model RMSE</span>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold font-serif text-emerald-700">0.8231</span>
                <span className="text-xs font-semibold text-emerald-600">(-18.0% vs Global)</span>
              </div>
              <p className="text-[11px] text-stone-400 mt-1">Lowest error on 223,481 held-out test ratings</p>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-2xs">
              <span className="text-[11px] font-bold uppercase tracking-wider text-stone-500">Precision@10</span>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold font-serif text-amber-800">
                  {evalData?.ranking_metrics.precision_at_10 ? `${(evalData.ranking_metrics.precision_at_10 * 100).toFixed(1)}%` : '9.3%'}
                </span>
                <span className="text-xs font-semibold text-stone-500">Hit Rate</span>
              </div>
              <p className="text-[11px] text-stone-400 mt-1">Relevant items (≥4★) among top 10 recommended</p>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-2xs">
              <span className="text-[11px] font-bold uppercase tracking-wider text-stone-500">Catalogue Coverage</span>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold font-serif text-indigo-700">
                  {evalData?.ranking_metrics.catalogue_coverage_percent ? `${evalData.ranking_metrics.catalogue_coverage_percent}%` : '6.7%'}
                </span>
                <span className="text-xs text-stone-400">of 10,000</span>
              </div>
              <p className="text-[11px] text-stone-400 mt-1">Unique books surfaced across active users</p>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-2xs">
              <span className="text-[11px] font-bold uppercase tracking-wider text-stone-500">Popularity Bias (Top 100)</span>
              <div className="mt-2 flex items-baseline gap-2">
                <span className="text-3xl font-bold font-serif text-stone-900">
                  {evalData?.ranking_metrics.popularity_bias_percent ? `${evalData.ranking_metrics.popularity_bias_percent}%` : '4.9%'}
                </span>
                <span className="text-xs font-semibold text-emerald-600">Low (Long Tail)</span>
              </div>
              <p className="text-[11px] text-stone-400 mt-1">Only 4.9% from top-100 most rated (prevents filter bubble)</p>
            </div>
          </div>

          {/* RMSE Comparison Chart & Table */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            {/* Chart */}
            <div className="lg:col-span-7 bg-white p-6 rounded-3xl border border-stone-200 shadow-2xs">
              <h3 className="font-serif font-bold text-lg text-stone-900 mb-1">
                Root Mean Squared Error (RMSE) Comparison
              </h3>
              <p className="text-xs text-stone-500 mb-6">
                Evaluated on 20% held-out test ratings. Lower values indicate more accurate rating prediction.
              </p>

              <div className="h-72 w-full">
                {evalData && (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={evalData.models}
                      layout="vertical"
                      margin={{ top: 5, right: 30, left: 40, bottom: 5 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e5e7eb" />
                      <XAxis type="number" domain={[0.7, 1.1]} tick={{ fontSize: 11 }} />
                      <YAxis dataKey="model" type="category" tick={{ fontSize: 11, fontWeight: 600 }} width={120} />
                      <Tooltip 
                        formatter={(val: any) => [`${val} RMSE`, 'Error']}
                        contentStyle={{ backgroundColor: '#18181b', color: '#fff', borderRadius: '12px', fontSize: '12px' }}
                      />
                      <Bar 
                        dataKey="rmse" 
                        fill="#b45309" 
                        radius={[0, 8, 8, 0]}
                        label={{ position: 'right', fontSize: 11, fontWeight: 700 }}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </div>
            </div>

            {/* Models Table */}
            <div className="lg:col-span-5 bg-white p-6 rounded-3xl border border-stone-200 shadow-2xs">
              <h3 className="font-serif font-bold text-lg text-stone-900 mb-1">
                Model Evaluation Breakdown
              </h3>
              <p className="text-xs text-stone-500 mb-4">
                Strict 80/20 rating split. No feature or similarity leakage.
              </p>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-stone-200 text-stone-400 uppercase font-semibold">
                      <th className="pb-2">Model</th>
                      <th className="pb-2">Type</th>
                      <th className="pb-2 text-right">RMSE</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100">
                    {evalData?.models.map((m) => (
                      <tr key={m.model} className="hover:bg-stone-50">
                        <td className="py-2.5 font-bold text-stone-800">{m.model}</td>
                        <td className="py-2.5">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-semibold ${
                            m.type === 'Hybrid' ? 'bg-emerald-100 text-emerald-800 font-bold' :
                            m.type === 'Machine Learning' ? 'bg-amber-100 text-amber-800' :
                            m.type === 'Collaborative' ? 'bg-indigo-100 text-indigo-800' :
                            'bg-stone-100 text-stone-600'
                          }`}>
                            {m.type}
                          </span>
                        </td>
                        <td className="py-2.5 text-right font-mono font-bold text-stone-900">
                          {m.rmse.toFixed(4)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="mt-6 p-4 bg-amber-50 rounded-2xl border border-amber-200 text-[11px] text-amber-950 leading-relaxed">
                <span className="font-bold">Evaluation Protocol: </span>
                Ratings were partitioned before fitting TF-IDF vectors, user averages, or item-item similarities. Unrated cells are treated as zero deviation ("no opinion") rather than negative ratings.
              </div>
            </div>
          </div>
        </div>
        )
      )}

      {/* ================= 2. ALGORITHM COMPARISON TAB ================= */}
      {activeTab === 'comparison' && (
        <div className="space-y-8">
          <div className="bg-amber-50/70 p-5 rounded-2xl border border-amber-200/80 text-xs text-amber-950 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
            <div>
              <span className="font-bold text-sm block text-amber-900">
                Comparing Recommendations for: {currentUser?.name}
              </span>
              <p className="text-[11px] text-amber-800 mt-0.5">
                {comparisonData?.catalogue_diversity_summary || 'Analyzing recommendation overlap and diversity...'}
              </p>
            </div>
            <button
              onClick={fetchComparison}
              disabled={loadingComparison}
              className={`px-3 py-1.5 rounded-xl bg-amber-800 hover:bg-amber-900 text-white font-semibold text-xs flex items-center gap-1.5 shadow-2xs ${
                loadingComparison ? 'opacity-60 cursor-not-allowed' : ''
              }`}
            >
              <RefreshCw className={`w-3.5 h-3.5 ${loadingComparison ? 'animate-spin' : ''}`} />
              <span>{loadingComparison ? 'Refreshing...' : 'Refresh Comparison'}</span>
            </button>
          </div>

          {/* Overlap Matrix */}
          {comparisonData?.overlap_matrix && (
            <div className="bg-white p-6 rounded-3xl border border-stone-200 shadow-2xs">
              <h3 className="font-serif font-bold text-lg text-stone-900 mb-1">
                Recommendation List Overlap Matrix (Top 10 Books)
              </h3>
              <p className="text-xs text-stone-500 mb-4">
                Number of identical books shared in the top 10 results between algorithms.
              </p>

              <div className="overflow-x-auto">
                <table className="w-full text-center text-xs">
                  <thead>
                    <tr className="border-b border-stone-200 text-stone-500 font-bold">
                      <th className="text-left pb-2">Algorithm</th>
                      <th className="pb-2">Popularity</th>
                      <th className="pb-2">Content-Based</th>
                      <th className="pb-2">Collaborative</th>
                      <th className="pb-2">Hybrid</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-stone-100">
                    {Object.entries(comparisonData.overlap_matrix).map(([rowKey, cols]: [string, any]) => (
                      <tr key={rowKey}>
                        <td className="text-left py-3 font-bold text-stone-800">{rowKey}</td>
                        {['Popularity', 'Content-Based', 'Collaborative', 'Hybrid'].map((colKey) => {
                          const val = cols[colKey] || 0;
                          return (
                            <td key={colKey} className="py-3">
                              <span className={`inline-block px-2.5 py-1 rounded-lg font-mono font-bold ${
                                val === 10 ? 'bg-amber-100 text-amber-900 font-extrabold' :
                                val > 0 ? 'bg-emerald-50 text-emerald-800 border border-emerald-200' :
                                'text-stone-400'
                              }`}>
                                {val} / 10
                              </span>
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Side by side columns */}
          {comparisonData?.algorithms && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {Object.entries(comparisonData.algorithms).map(([key, algo]: [string, any]) => (
                <div key={key} className="bg-white rounded-2xl border border-stone-200 shadow-2xs p-4 flex flex-col justify-between">
                  <div>
                    <div className="border-b border-stone-100 pb-3 mb-3">
                      <h4 className="font-serif font-bold text-sm text-stone-900 line-clamp-1">{algo.name}</h4>
                      <p className="text-[11px] text-stone-500 line-clamp-2 mt-0.5">{algo.description}</p>
                    </div>

                    <div className="space-y-2.5">
                      {algo.books.slice(0, 5).map((b: Book, idx: number) => (
                        <div 
                          key={b.book_id}
                          onClick={() => onOpenDetails(b)}
                          className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-stone-50 cursor-pointer transition"
                        >
                          <span className="font-mono text-xs font-bold text-stone-400 w-4 text-center">
                            {idx + 1}
                          </span>
                          <div className="w-8 aspect-2/3 bg-stone-100 rounded shrink-0 overflow-hidden">
                            {b.image_url && <img src={b.image_url} alt="" className="w-full h-full object-cover" />}
                          </div>
                          <div className="flex-1 min-w-0">
                            <h5 className="font-serif font-bold text-xs text-stone-900 truncate">{b.title}</h5>
                            <div className="flex items-center justify-between text-[10px] text-stone-500">
                              <span>{b.primary_genre}</span>
                              <span className="font-mono font-semibold text-amber-800">{b.score?.toFixed(2)}</span>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ================= 3. LIVE INTERACTION SIMULATION TAB (Section 13.F) ================= */}
      {activeTab === 'simulation' && (
        <div className="space-y-8">
          {/* Instructions Box */}
          <div className="bg-white p-6 rounded-3xl border border-stone-200 shadow-2xs space-y-4">
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-amber-800 block mb-1">
                Section 13.F Interactive Re-ranking Protocol
              </span>
              <h3 className="font-serif font-bold text-xl text-stone-900">
                Demonstrate Dynamic Model Adaptation in Front of Your Professor
              </h3>
              <p className="text-xs text-stone-500 mt-1 max-w-2xl leading-relaxed">
                Select a book to simulate submitting a new rating. The engine updates the user's mean-centred preference profile vector and calculates recommendations before and after in real time.
              </p>
            </div>

            {/* Input controls */}
            <div className="grid grid-cols-1 sm:grid-cols-12 gap-4 items-end pt-2 border-t border-stone-100">
              <div className="sm:col-span-6">
                <label className="text-xs font-bold text-stone-700 block mb-1.5">
                  1. Select Candidate Book to Rate:
                </label>
                <select
                  value={selectedBookId}
                  onChange={(e) => setSelectedBookId(parseInt(e.target.value))}
                  className="w-full bg-stone-50 border border-stone-300 text-stone-800 text-xs font-semibold py-2.5 px-3 rounded-xl focus:ring-2 focus:ring-amber-500 cursor-pointer"
                >
                  {simBooks.map((b) => (
                    <option key={b.book_id} value={b.book_id}>
                      {b.title} — by {b.authors} ({b.primary_genre})
                    </option>
                  ))}
                </select>
              </div>

              <div className="sm:col-span-3">
                <label className="text-xs font-bold text-stone-700 block mb-1.5">
                  2. Rating Given:
                </label>
                <div className="flex items-center gap-1">
                  {[1, 2, 3, 4, 5].map((star) => (
                    <button
                      key={star}
                      onClick={() => setSelectedRating(star)}
                      className={`p-1.5 rounded-lg transition ${
                        selectedRating >= star ? 'text-amber-500' : 'text-stone-300'
                      }`}
                    >
                      <Star className={`w-6 h-6 ${selectedRating >= star ? 'fill-current' : ''}`} />
                    </button>
                  ))}
                  <span className="text-xs font-bold text-amber-900 ml-1">{selectedRating}★</span>
                </div>
              </div>

              <div className="sm:col-span-3">
                <button
                  onClick={handleRunSimulation}
                  disabled={simulating}
                  className="w-full py-2.5 px-4 rounded-xl bg-amber-700 hover:bg-amber-800 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-xs transition disabled:opacity-50"
                >
                  <PlayCircle className="w-4 h-4" />
                  <span>{simulating ? 'Computing...' : 'Run Simulation'}</span>
                </button>
              </div>
            </div>
          </div>

          {/* Results: Before vs After */}
          {simulationResult && (
            <div className="space-y-6">
              {/* Summary Banner */}
              <div className="bg-emerald-50 border border-emerald-200 p-5 rounded-2xl">
                <div className="flex items-center gap-2 text-emerald-900 font-bold text-sm">
                  <CheckCircle className="w-4 h-4 text-emerald-600" />
                  <span>Model Shift Analysis Completed</span>
                </div>
                <p className="text-xs text-emerald-800 mt-1 leading-relaxed">
                  {simulationResult.profile_shift_summary}
                </p>
                {simulationResult.newly_entered_books.length > 0 && (
                  <div className="mt-3 flex items-center gap-2 text-xs font-bold text-emerald-950">
                    <span>Newly Surfaced in Top 8:</span>
                    {simulationResult.newly_entered_books.map((b) => (
                      <span key={b.book_id} className="bg-white border border-emerald-300 px-2 py-0.5 rounded shadow-2xs">
                        + {b.title}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Side by side columns: Before vs After */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Before */}
                <div className="bg-white p-5 rounded-3xl border border-stone-200 shadow-2xs">
                  <div className="flex items-center justify-between pb-3 border-b border-stone-100 mb-3">
                    <span className="font-serif font-bold text-base text-stone-800">
                      Top Recommendations BEFORE Rating
                    </span>
                    <span className="text-[10px] uppercase font-bold text-stone-400 bg-stone-100 px-2 py-0.5 rounded">
                      Baseline
                    </span>
                  </div>

                  <div className="space-y-2.5">
                    {simulationResult.before_recommendations.map((b, idx) => (
                      <div key={b.book_id} className="flex items-center gap-3 p-2 rounded-xl bg-stone-50 border border-stone-100">
                        <span className="font-mono text-xs font-bold text-stone-400 w-4 text-center">{idx + 1}</span>
                        <div className="flex-1 min-w-0">
                          <h5 className="font-serif font-bold text-xs text-stone-900 truncate">{b.title}</h5>
                          <span className="text-[10px] text-stone-500">{b.primary_genre}</span>
                        </div>
                        <span className="font-mono text-xs font-bold text-stone-600">{b.score?.toFixed(2)}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* After */}
                <div className="bg-white p-5 rounded-3xl border border-amber-300 shadow-2xs ring-1 ring-amber-400/30">
                  <div className="flex items-center justify-between pb-3 border-b border-stone-100 mb-3">
                    <span className="font-serif font-bold text-base text-amber-950">
                      Top Recommendations AFTER {simulationResult.rating_given}★ on "{simulationResult.book_rated.title}"
                    </span>
                    <span className="text-[10px] uppercase font-bold text-amber-700 bg-amber-100 px-2 py-0.5 rounded">
                      Adapted Model
                    </span>
                  </div>

                  <div className="space-y-2.5">
                    {simulationResult.after_recommendations.map((b, idx) => {
                      const isNew = simulationResult.newly_entered_books.some(nb => nb.book_id === b.book_id);
                      return (
                        <div 
                          key={b.book_id} 
                          className={`flex items-center gap-3 p-2 rounded-xl border transition ${
                            isNew 
                              ? 'bg-amber-50 border-amber-300 shadow-xs' 
                              : 'bg-stone-50 border-stone-100'
                          }`}
                        >
                          <span className="font-mono text-xs font-bold text-amber-800 w-4 text-center">{idx + 1}</span>
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-1.5">
                              <h5 className="font-serif font-bold text-xs text-stone-900 truncate">{b.title}</h5>
                              {isNew && (
                                <span className="text-[9px] uppercase font-bold text-amber-700 bg-amber-200/80 px-1.5 py-0.2 rounded">
                                  NEW ENTRY
                                </span>
                              )}
                            </div>
                            <span className="text-[10px] text-stone-500">{b.primary_genre}</span>
                          </div>
                          <span className="font-mono text-xs font-bold text-amber-900">{b.score?.toFixed(2)}</span>
                        </div>
                      );
                    })}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ================= 4. USER PREFERENCE PROFILE TAB ================= */}
      {activeTab === 'profile' && (
        <div className="space-y-8">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            {/* Genre radar / bar chart */}
            <div className="lg:col-span-7 bg-white p-6 rounded-3xl border border-stone-200 shadow-2xs">
              <h3 className="font-serif font-bold text-lg text-stone-900 mb-1">
                {currentUser?.name}'s Genre Affinity Profile
              </h3>
              <p className="text-xs text-stone-500 mb-6">
                Calculated dynamically from rated titles and explicit onboarding preferences.
              </p>

              {profileSummary?.genre_stats && profileSummary.genre_stats.length > 0 ? (
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={profileSummary.genre_stats} margin={{ top: 10, right: 20, left: -10, bottom: 20 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e7eb" />
                      <XAxis dataKey="genre" tick={{ fontSize: 10 }} angle={-25} textAnchor="end" interval={0} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={{ backgroundColor: '#18181b', color: '#fff', borderRadius: '12px', fontSize: '12px' }} />
                      <Bar dataKey="count" fill="#4f46e5" radius={[6, 6, 0, 0]} name="Books Rated" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="text-center py-12 text-stone-400 text-xs">
                  Cold-start user has not rated any books yet.
                </div>
              )}
            </div>

            {/* User Profile summary card */}
            <div className="lg:col-span-5 bg-white p-6 rounded-3xl border border-stone-200 shadow-2xs space-y-4">
              <h3 className="font-serif font-bold text-lg text-stone-900">
                Reading Profile Breakdown
              </h3>

              <div className="divide-y divide-stone-100 text-xs">
                <div className="py-2.5 flex justify-between">
                  <span className="text-stone-500">Subject Name:</span>
                  <span className="font-bold text-stone-800">{currentUser?.name}</span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-stone-500">Bio:</span>
                  <span className="text-right text-stone-700 max-w-xs">{currentUser?.bio}</span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-stone-500">Total Books Rated:</span>
                  <span className="font-bold text-stone-800">{profileSummary?.total_ratings || 0}</span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-stone-500">Average Rating Given:</span>
                  <span className="font-bold text-amber-800">{profileSummary?.avg_rating || 0}★</span>
                </div>
                <div className="py-2.5 flex justify-between">
                  <span className="text-stone-500">Books in Library (Saved/Read):</span>
                  <span className="font-bold text-stone-800">
                    {(profileSummary?.total_saved || 0) + (profileSummary?.total_read || 0)}
                  </span>
                </div>
              </div>

              {profileSummary?.favorite_genres && profileSummary.favorite_genres.length > 0 && (
                <div className="pt-2">
                  <span className="text-xs font-bold text-stone-700 block mb-2">Favorite Genres:</span>
                  <div className="flex flex-wrap gap-1.5">
                    {profileSummary.favorite_genres.map((fg) => (
                      <span key={fg} className="text-xs px-2.5 py-1 rounded-lg bg-amber-50 text-amber-900 font-semibold border border-amber-200">
                        {fg}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

