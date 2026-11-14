import React, { useState, useEffect } from 'react';
import { 
  Sparkles, 
  TrendingUp, 
  Compass, 
  BookMarked, 
  ArrowRight, 
  RefreshCw, 
  Clock, 
  Star, 
  Bookmark, 
  Heart, 
  ThumbsDown, 
  CheckCircle,
  Activity,
  Layers
} from 'lucide-react';
import { Book, UserActivityEvent } from '../types';
import { api } from '../services/api';
import { useUser } from '../context/UserContext';
import { BookCard } from '../components/BookCard';

interface HomeProps {
  onOpenDetails: (book: Book) => void;
  onNavigate: (tab: string) => void;
}

export const Home: React.FC<HomeProps> = ({ onOpenDetails, onNavigate }) => {
  const { currentUser, profileSummary, refreshUserProfile } = useUser();
  const [forYouRecs, setForYouRecs] = useState<Book[]>([]);
  const [becauseLiked, setBecauseLiked] = useState<{ source_book: Book | null; recommendations: Book[] }>({
    source_book: null,
    recommendations: []
  });
  const [popularRecs, setPopularRecs] = useState<Book[]>([]);
  const [discoverRecs, setDiscoverRecs] = useState<Book[]>([]);
  const [activity, setActivity] = useState<UserActivityEvent[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [lastRefreshed, setLastRefreshed] = useState<string>('Just now');

  const loadData = async () => {
    if (!currentUser) return;
    setLoading(true);
    try {
      const [foryou, because, popular, discover, actList] = await Promise.all([
        api.getForYou(currentUser.user_id, 'hybrid', 0.5, 6),
        api.getBecauseYouLiked(currentUser.user_id, undefined, 6),
        api.getPopular(currentUser.user_id, undefined, 6),
        api.getDiscoverNew(currentUser.user_id, 6),
        api.getActivity(currentUser.user_id, 6)
      ]);
      setForYouRecs(foryou.recommendations);
      setBecauseLiked(because);
      setPopularRecs(popular.recommendations);
      setDiscoverRecs(discover.recommendations);
      setActivity(actList);
      setLastRefreshed(new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }));
    } catch (err) {
      console.error('Error loading home data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleManualRefresh = async () => {
    if (!currentUser || refreshing) return;
    setRefreshing(true);
    try {
      await api.refreshRecommendations(currentUser.user_id, 'hybrid', 0.5);
      await Promise.all([loadData(), refreshUserProfile()]);
    } catch (err) {
      console.error('Failed to refresh recommendations:', err);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [currentUser]);

  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'rating': return <Star className="w-3.5 h-3.5 text-amber-500 fill-current" />;
      case 'library': return <Bookmark className="w-3.5 h-3.5 text-amber-600" />;
      case 'view': return <Clock className="w-3.5 h-3.5 text-indigo-500" />;
      case 'like': return <Heart className="w-3.5 h-3.5 text-rose-500 fill-current" />;
      case 'dislike': return <ThumbsDown className="w-3.5 h-3.5 text-stone-500" />;
      default: return <Activity className="w-3.5 h-3.5 text-stone-400" />;
    }
  };

  return (
    <div className="space-y-10 pb-16">
      {/* Editorial Hero Banner */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-stone-900 via-amber-950 to-stone-900 text-white p-8 sm:p-12 shadow-xl border border-amber-900/40">
        <div className="relative z-10 max-w-2xl">
          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-500/20 text-amber-300 text-xs font-semibold mb-4 border border-amber-500/30">
            <Sparkles className="w-3.5 h-3.5" />
            <span>AI-Driven Personalized Recommendation Engine</span>
          </div>

          <h1 className="font-serif text-3xl sm:text-4xl lg:text-5xl font-bold tracking-tight text-amber-50 leading-tight">
            Welcome back, {currentUser?.name || 'Reader'}
          </h1>

          <p className="mt-3 text-stone-300 text-sm sm:text-base leading-relaxed">
            {profileSummary?.favorite_genres && profileSummary.favorite_genres.length > 0
              ? `Tuned to your affinity for ${profileSummary.favorite_genres.join(', ')}. Recommendations dynamically adapt as you rate, save, and explore.`
              : 'Discover acclaimed titles tailored to your reading profile with hybrid machine learning models.'}
          </p>

          <div className="mt-6 flex flex-wrap gap-4 items-center">
            <button
              onClick={() => onNavigate('foryou')}
              className="px-5 py-2.5 rounded-xl bg-amber-600 hover:bg-amber-700 text-white font-semibold text-sm shadow-md transition flex items-center gap-2"
            >
              <span>Explore Personalized Feed</span>
              <ArrowRight className="w-4 h-4" />
            </button>

            <button
              onClick={() => onNavigate('insights')}
              className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-stone-200 text-sm font-medium transition backdrop-blur border border-white/10"
            >
              Inspect ML Algorithm & Metrics
            </button>
          </div>
        </div>

        {/* Telemetry card overlay */}
        <div className="hidden lg:flex absolute right-12 top-1/2 -translate-y-1/2 flex-col gap-2.5 w-72 bg-white/5 backdrop-blur-md p-5 rounded-2xl border border-white/10">
          <div className="flex items-center justify-between text-xs uppercase tracking-wider text-amber-400 font-bold border-b border-white/10 pb-2">
            <span>Model Telemetry</span>
            <span className="text-[10px] text-emerald-400 font-mono">Active</span>
          </div>
          <div className="flex justify-between items-center py-0.5 text-xs">
            <span className="text-stone-300">Ratings Recorded</span>
            <span className="font-bold text-white font-mono">{profileSummary?.total_ratings || 0} books</span>
          </div>
          <div className="flex justify-between items-center py-0.5 text-xs">
            <span className="text-stone-300">Positive Signals</span>
            <span className="font-bold text-emerald-300 font-mono">{profileSummary?.positive_signals_count || 0}</span>
          </div>
          <div className="flex justify-between items-center py-0.5 text-xs">
            <span className="text-stone-300">Negative Feedback</span>
            <span className="font-bold text-rose-300 font-mono">{profileSummary?.negative_signals_count || 0}</span>
          </div>
          <div className="flex justify-between items-center pt-2 border-t border-white/10 text-xs text-stone-400">
            <span>Last Recalculation:</span>
            <span className="font-mono text-amber-200 text-[11px]">{lastRefreshed}</span>
          </div>
        </div>
      </section>

      {/* Section 1: Recommended for You (Hybrid) with Refresh Button (Section 8.A & 8.F) */}
      <section>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-amber-700" />
              <h2 className="font-serif text-2xl font-bold text-stone-900">Recommended for You</h2>
            </div>
            <p className="text-xs text-stone-500 mt-0.5">
              Hybrid blend combining content similarity with item-based collaborative filtering.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={handleManualRefresh}
              disabled={refreshing}
              className={`px-3.5 py-1.5 rounded-xl bg-amber-50 hover:bg-amber-100 text-amber-900 border border-amber-200 font-semibold text-xs flex items-center gap-1.5 shadow-2xs transition ${
                refreshing ? 'opacity-70 cursor-wait' : ''
              }`}
            >
              <RefreshCw className={`w-3.5 h-3.5 text-amber-700 ${refreshing ? 'animate-spin' : ''}`} />
              <span>{refreshing ? 'Updating Models...' : 'Refresh Recommendations'}</span>
            </button>

            <button
              onClick={() => onNavigate('foryou')}
              className="text-xs font-bold text-amber-800 hover:text-amber-950 flex items-center gap-1 pl-1"
            >
              <span>View All</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        {loading ? (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className="aspect-2/3 bg-stone-200 animate-pulse rounded-2xl" />
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
            {forYouRecs.map((b) => (
              <BookCard key={b.book_id} book={b} onOpenDetails={onOpenDetails} onRefresh={loadData} />
            ))}
          </div>
        )}
      </section>

      {/* Section 2: Recent Activity & Recommendation Insights Dashboard (Section 8.C & 8.D) */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Activity List */}
        <div className="lg:col-span-2 bg-white p-6 rounded-3xl border border-stone-200 shadow-2xs">
          <div className="flex items-center justify-between pb-3 border-b border-stone-100 mb-4">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-amber-700" />
              <h3 className="font-serif font-bold text-lg text-stone-900">Your Recent Activity</h3>
            </div>
            <span className="text-[11px] text-stone-400 font-medium">Logged in SQLite DB</span>
          </div>

          {activity.length === 0 ? (
            <p className="text-xs text-stone-500 py-4 text-center">
              No recent activity recorded yet. Rate a book or explore a title to build your behavioral profile.
            </p>
          ) : (
            <div className="space-y-2.5">
              {activity.map((ev, idx) => (
                <div 
                  key={idx}
                  onClick={() => ev.book && onOpenDetails(ev.book)}
                  className="flex items-center justify-between p-2.5 rounded-xl bg-stone-50 hover:bg-stone-100/80 border border-stone-100 transition cursor-pointer"
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="w-7 h-7 rounded-lg bg-white border border-stone-200 flex items-center justify-center shrink-0 shadow-2xs">
                      {getActivityIcon(ev.type)}
                    </div>
                    <div className="min-w-0">
                      <p className="text-xs font-semibold text-stone-800 truncate">
                        {ev.book ? ev.book.title : `Book #${ev.book_id}`}
                      </p>
                      <p className="text-[11px] text-stone-500">
                        {ev.details}
                      </p>
                    </div>
                  </div>
                  <span className="text-[10px] font-mono text-stone-400 whitespace-nowrap pl-2">
                    {ev.timestamp ? new Date(ev.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : ''}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recommendation Insights Card */}
        <div className="bg-gradient-to-br from-amber-50/70 to-stone-50 p-6 rounded-3xl border border-amber-200/80 shadow-2xs flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 pb-3 border-b border-amber-200/60 mb-4">
              <Layers className="w-4 h-4 text-amber-800" />
              <h3 className="font-serif font-bold text-lg text-stone-900">Recommendation Insights</h3>
            </div>

            <div className="space-y-3 text-xs">
              <div>
                <span className="text-[11px] uppercase tracking-wider text-stone-500 font-bold block mb-1">
                  Primary Taste Affinities
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {profileSummary?.favorite_genres && profileSummary.favorite_genres.length > 0 ? (
                    profileSummary.favorite_genres.map((g) => (
                      <span key={g} className="px-2 py-0.5 rounded-md bg-white border border-amber-200 text-amber-900 font-semibold text-[11px] shadow-2xs">
                        {g}
                      </span>
                    ))
                  ) : (
                    <span className="text-stone-400 italic">No genres configured</span>
                  )}
                </div>
              </div>

              <div className="pt-2 border-t border-amber-200/40">
                <span className="text-[11px] uppercase tracking-wider text-stone-500 font-bold block mb-1">
                  Behavioral Signal Distribution
                </span>
                <div className="grid grid-cols-2 gap-2 mt-1.5">
                  <div className="bg-white p-2 rounded-xl border border-stone-200 shadow-2xs">
                    <span className="text-[10px] text-emerald-700 font-bold block">Positive Evidence</span>
                    <span className="text-base font-bold text-stone-900 font-mono">
                      {profileSummary?.positive_signals_count || 0}
                    </span>
                  </div>
                  <div className="bg-white p-2 rounded-xl border border-stone-200 shadow-2xs">
                    <span className="text-[10px] text-rose-700 font-bold block">Negative Signals</span>
                    <span className="text-base font-bold text-stone-900 font-mono">
                      {profileSummary?.negative_signals_count || 0}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-amber-200/60 flex items-center justify-between text-[11px] text-stone-500">
            <span>Model: Hybrid Fusion</span>
            <span className="text-emerald-700 font-bold flex items-center gap-1">
              <CheckCircle className="w-3 h-3" /> Live Learning
            </span>
          </div>
        </div>
      </section>

      {/* Section 3: Because You Liked This Book (Section 8.B) */}
      {becauseLiked.source_book && (
        <section className="bg-amber-50/60 p-6 sm:p-8 rounded-3xl border border-amber-200/60">
          <div className="flex items-center justify-between mb-5">
            <div>
              <div className="flex items-center gap-2">
                <BookMarked className="w-5 h-5 text-amber-800" />
                <h2 className="font-serif text-xl sm:text-2xl font-bold text-stone-900">
                  Because You Liked <span className="text-amber-900">"{becauseLiked.source_book.title}"</span>
                </h2>
              </div>
              <p className="text-xs text-stone-600 mt-0.5">
                Nearest neighbors computed using TF-IDF cosine similarity over metadata and reader tags.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
            {becauseLiked.recommendations.map((b) => (
              <BookCard key={b.book_id} book={b} onOpenDetails={onOpenDetails} onRefresh={loadData} />
            ))}
          </div>
        </section>
      )}

      {/* Section 4: Popular Books (Baseline) */}
      <section>
        <div className="flex items-center justify-between mb-5">
          <div>
            <div className="flex items-center gap-2">
              <TrendingUp className="w-5 h-5 text-amber-700" />
              <h2 className="font-serif text-2xl font-bold text-stone-900">Popular & Acclaimed Books</h2>
            </div>
            <p className="text-xs text-stone-500 mt-0.5">
              Ranked using Bayesian Weighted Rating to avoid raw count bias.
            </p>
          </div>
          <button
            onClick={() => onNavigate('discover')}
            className="text-xs font-bold text-amber-800 hover:text-amber-950 flex items-center gap-1"
          >
            <span>Explore Catalog</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
          {popularRecs.map((b) => (
            <BookCard key={b.book_id} book={b} onOpenDetails={onOpenDetails} onRefresh={loadData} />
          ))}
        </div>
      </section>

      {/* Section 5: Discover Something New (Serendipity) */}
      <section className="bg-stone-100 p-6 sm:p-8 rounded-3xl border border-stone-200">
        <div className="flex items-center justify-between mb-5">
          <div>
            <div className="flex items-center gap-2">
              <Compass className="w-5 h-5 text-stone-800" />
              <h2 className="font-serif text-xl sm:text-2xl font-bold text-stone-900">Discover Something New</h2>
            </div>
            <p className="text-xs text-stone-600 mt-0.5">
              High-quality titles from genres outside your frequent reading history to combat filter bubbles.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
          {discoverRecs.map((b) => (
            <BookCard key={b.book_id} book={b} onOpenDetails={onOpenDetails} onRefresh={loadData} />
          ))}
        </div>
      </section>
    </div>
  );
};
