import React, { useState, useEffect, useRef } from 'react';
import { X, Star, ShoppingBag, Sparkles, Tag, Heart, ThumbsDown, BookOpen } from 'lucide-react';
import { Book } from '../types';
import { api } from '../services/api';
import { useUser } from '../context/UserContext';

interface BookModalProps {
  book: Book | null;
  onClose: () => void;
  onRefresh?: () => void;
}

export const BookModal: React.FC<BookModalProps> = ({ book, onClose, onRefresh }) => {
  const { currentUser, refreshUserProfile } = useUser();
  const [details, setDetails] = useState<Book | null>(book);
  const [similarBooks, setSimilarBooks] = useState<Book[]>([]);
  const [rating, setRating] = useState<number | null>(book?.user_rating || null);
  const [status, setStatus] = useState<string>(book?.library_status || '');
  const [liked, setLiked] = useState<boolean>(book?.is_liked || false);
  const [disliked, setDisliked] = useState<boolean>(book?.is_disliked || false);
  const [purchaseSuccess, setPurchaseSuccess] = useState(false);
  const [imgError, setImgError] = useState(false);
  const [activeBook, setActiveBook] = useState<Book | null>(book);
  const modalBodyRef = useRef<HTMLDivElement>(null);

  // Sync activeBook when parent passes a different book
  useEffect(() => {
    setActiveBook(book);
  }, [book]);

  // Close modal on Escape key and lock background page scroll
  useEffect(() => {
    if (!activeBook) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);

    return () => {
      document.body.style.overflow = prevOverflow;
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [Boolean(activeBook), onClose]);

  // Active viewing duration tracking (Section 5.F)
  const activeDurationRef = useRef<number>(0);
  const lastActiveTimestampRef = useRef<number>(Date.now());
  const isHiddenRef = useRef<boolean>(document.hidden);
  const reportedRef = useRef<boolean>(false);

  useEffect(() => {
    if (!activeBook) return;
    setDetails(activeBook);
    setRating(activeBook.user_rating || null);
    setStatus(activeBook.library_status || '');
    setLiked(activeBook.is_liked || false);
    setDisliked(activeBook.is_disliked || false);
    setPurchaseSuccess(false);
    setImgError(false);

    // Scroll modal back to top when switching books
    if (modalBodyRef.current) {
      modalBodyRef.current.scrollTop = 0;
    }

    // Reset duration timers
    activeDurationRef.current = 0;
    lastActiveTimestampRef.current = Date.now();
    isHiddenRef.current = document.hidden;
    reportedRef.current = false;

    // Listen for tab visibility changes (Section 5.F.2)
    const handleVisibilityChange = () => {
      const now = Date.now();
      if (document.hidden) {
        if (!isHiddenRef.current) {
          activeDurationRef.current += (now - lastActiveTimestampRef.current) / 1000;
        }
        isHiddenRef.current = true;
      } else {
        lastActiveTimestampRef.current = now;
        isHiddenRef.current = false;
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);

    // Fetch full details and similar books
    let cancelled = false;
    const fetchFull = async () => {
      try {
        const res = await api.getBookDetails(activeBook.book_id);
        if (!cancelled) {
          setDetails({ ...activeBook, ...res.book });
          setSimilarBooks(res.similar_books);
        }
      } catch (err) {
        console.error(err);
      }
    };
    fetchFull();

    // Clean up and report viewing duration on unmount / modal close (Section 5.F.4 & 5.F.5)
    return () => {
      cancelled = true;
      document.removeEventListener('visibilitychange', handleVisibilityChange);
      if (!reportedRef.current && currentUser && activeBook) {
        let finalSec = activeDurationRef.current;
        if (!isHiddenRef.current) {
          finalSec += (Date.now() - lastActiveTimestampRef.current) / 1000;
        }
        reportedRef.current = true;
        if (finalSec >= 1.0) {
          api.recordViewingDuration(currentUser.user_id, activeBook.book_id, Math.min(finalSec, 300.0)).catch(() => {});
        }
      }
    };
  }, [activeBook?.book_id, currentUser?.user_id]);

  if (!activeBook || !details) return null;

  const handleRate = async (star: number) => {
    if (!currentUser) return;
    try {
      await api.submitRating(currentUser.user_id, details.book_id, star);
      setRating(star);
      refreshUserProfile();
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error(err);
    }
  };

  const handleStatusChange = async (newStatus: 'saved' | 'reading' | 'read' | 'remove') => {
    if (!currentUser) return;
    try {
      await api.updateLibrary(currentUser.user_id, details.book_id, newStatus);
      setStatus(newStatus === 'remove' ? '' : newStatus);
      refreshUserProfile();
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error(err);
    }
  };

  const handleLike = async () => {
    if (!currentUser) return;
    try {
      const res = await api.toggleLike(currentUser.user_id, details.book_id);
      setLiked(res.liked);
      if (res.liked) setDisliked(false);
      refreshUserProfile();
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDislike = async () => {
    if (!currentUser) return;
    try {
      if (disliked) {
        await api.undoDislike(currentUser.user_id, details.book_id);
        setDisliked(false);
      } else {
        await api.dislikeRecommendation(currentUser.user_id, details.book_id);
        setDisliked(true);
        setLiked(false);
      }
      refreshUserProfile();
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error(err);
    }
  };

  const handlePurchase = async () => {
    if (!currentUser) return;
    try {
      await api.logInteraction(currentUser.user_id, details.book_id, 'purchase', 2.0);
      setPurchaseSuccess(true);
      refreshUserProfile();
      if (onRefresh) onRefresh();
      setTimeout(() => setPurchaseSuccess(false), 3000);
    } catch (err) {
      console.error(err);
    }
  };

  const ratingDescriptions: Record<number, string> = {
    5: "5★ Very Strong Positive",
    4: "4★ Positive Affinity",
    3: "3★ Neutral / Baseline",
    2: "2★ Negative Disregard",
    1: "1★ Very Strong Negative"
  };

  return (
    <div
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label={details.title}
      className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-stone-900/65 backdrop-blur-xs"
    >
      <div
        onClick={(e) => e.stopPropagation()}
        className="relative w-full max-w-3xl max-h-[90vh] flex flex-col bg-white rounded-3xl shadow-2xl border border-stone-200 overflow-hidden"
      >
        {/* Always-visible Close Button */}
        <button
          type="button"
          onClick={onClose}
          aria-label="Close modal"
          title="Close (Esc)"
          className="absolute top-3.5 right-3.5 z-20 p-2 text-stone-600 hover:text-stone-900 bg-white/95 hover:bg-stone-100 border border-stone-200 rounded-full transition shadow-sm cursor-pointer"
        >
          <X className="w-5 h-5" />
        </button>

        <div ref={modalBodyRef} className="overflow-y-auto flex-1 overscroll-contain">
          <div className="p-5 sm:p-8 flex flex-col md:flex-row gap-6 sm:gap-8">
          {/* Cover Column */}
          <div className="w-full md:w-56 shrink-0 flex flex-col items-center">
            <div className="w-44 md:w-full aspect-2/3 rounded-2xl overflow-hidden shadow-lg border border-stone-200 bg-stone-100">
              {!imgError && details.image_url ? (
                <img
                  src={details.image_url}
                  alt={details.title}
                  onError={() => setImgError(true)}
                  className="w-full h-full object-cover"
                />
              ) : (
                <div className="w-full h-full p-4 flex flex-col justify-between bg-stone-800 text-white">
                  <span className="text-[10px] uppercase font-bold text-amber-300">{details.primary_genre}</span>
                  <h4 className="font-serif font-bold text-sm">{details.title}</h4>
                  <p className="text-xs text-stone-400">{details.authors}</p>
                </div>
              )}
            </div>

            {/* Simulated Purchase Button */}
            <button
              onClick={handlePurchase}
              className={`mt-4 w-full py-2.5 px-4 rounded-xl text-xs font-bold flex items-center justify-center gap-2 transition shadow-xs ${
                purchaseSuccess
                  ? 'bg-emerald-600 text-white'
                  : 'bg-stone-900 text-white hover:bg-amber-800'
              }`}
            >
              <ShoppingBag className="w-4 h-4" />
              <span>{purchaseSuccess ? 'Added to In-App Orders!' : 'Simulate Book Purchase'}</span>
            </button>
            <p className="text-[10px] text-stone-400 mt-1 text-center">
              Simulates in-app checkout (+2.0 preference weight)
            </p>

            {/* Quick Preference Buttons: Like & Dislike */}
            <div className="mt-3 w-full grid grid-cols-2 gap-2">
              <button
                onClick={handleLike}
                className={`py-2 px-3 rounded-xl text-xs font-semibold flex items-center justify-center gap-1.5 border transition ${
                  liked 
                    ? 'bg-rose-50 border-rose-300 text-rose-700 font-bold'
                    : 'bg-stone-50 border-stone-200 text-stone-700 hover:bg-rose-50 hover:text-rose-600'
                }`}
              >
                <Heart className={`w-3.5 h-3.5 ${liked ? 'fill-current text-rose-600' : ''}`} />
                <span>{liked ? 'Liked' : 'Like'}</span>
              </button>

              <button
                onClick={handleDislike}
                className={`py-2 px-3 rounded-xl text-xs font-semibold flex items-center justify-center gap-1.5 border transition ${
                  disliked 
                    ? 'bg-stone-900 border-stone-900 text-rose-300 font-bold'
                    : 'bg-stone-50 border-stone-200 text-stone-700 hover:bg-stone-100 hover:text-rose-700'
                }`}
              >
                <ThumbsDown className={`w-3.5 h-3.5 ${disliked ? 'fill-current' : ''}`} />
                <span>{disliked ? 'Disliked' : 'Dislike'}</span>
              </button>
            </div>
          </div>

          {/* Details Column */}
          <div className="flex-1 flex flex-col justify-between">
            <div>
              {/* Genre, Year, ISBN */}
              <div className="flex flex-wrap items-center gap-2 mb-2 pr-10">
                <span className="text-xs font-semibold px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800">
                  {details.primary_genre}
                </span>
                <span className="text-xs text-stone-400">Published {details.original_publication_year}</span>
                {details.isbn && (
                  <span className="text-xs font-mono text-stone-500 bg-stone-100 px-2 py-0.5 rounded">
                    ISBN: {details.isbn}
                  </span>
                )}
                {details.weighted_rating && (
                  <span className="text-xs text-stone-500 bg-stone-100 px-2 py-0.5 rounded">
                    WR: {details.weighted_rating.toFixed(2)}
                  </span>
                )}
              </div>

              {/* Title & Author */}
              <h2 className="font-serif text-2xl font-bold text-stone-900 leading-tight">
                {details.title}
              </h2>
              <p className="text-sm font-medium text-amber-900 mt-1">
                by {details.authors}
              </p>

              {/* Ratings Summary */}
              <div className="flex items-center gap-3 mt-3 py-2 px-3 bg-stone-50 rounded-xl border border-stone-100">
                <div className="flex items-center gap-1 text-amber-500 font-bold text-lg">
                  <Star className="w-5 h-5 fill-current" />
                  <span>{details.average_rating.toFixed(2)}</span>
                </div>
                <div className="text-xs text-stone-500 border-l border-stone-200 pl-3">
                  <p className="font-semibold text-stone-700">{details.ratings_count.toLocaleString()} ratings</p>
                  <p className="text-[11px] text-stone-400">Goodbooks-10k Verified Dataset</p>
                </div>
              </div>

              {/* Algorithm Explanation if present */}
              {details.explanation && (
                <div className="mt-4 p-3 bg-amber-50/80 border border-amber-200 rounded-xl text-xs text-amber-950">
                  <div className="flex items-center gap-1.5 font-bold text-amber-900 mb-1">
                    <Sparkles className="w-4 h-4 text-amber-600" />
                    <span>Explainable Recommendation Logic</span>
                  </div>
                  <p className="leading-relaxed">{details.explanation}</p>
                </div>
              )}

              {/* Book Synopsis & Verified Description (Section 7.B & 7.C) */}
              <div className="mt-4">
                <div className="flex items-center justify-between mb-1.5">
                  <h4 className="text-xs font-semibold text-stone-700 uppercase tracking-wider flex items-center gap-1">
                    <BookOpen className="w-3.5 h-3.5 text-amber-700" />
                    <span>Book Synopsis & Summary</span>
                  </h4>
                  {details.description_source && details.description_source !== 'none' && (
                    <span className="text-[10px] font-semibold px-2 py-0.5 rounded-md bg-emerald-100 text-emerald-800">
                      Verified {details.description_source}
                    </span>
                  )}
                </div>

                {details.description ? (
                  <p className="text-xs text-stone-700 leading-relaxed max-h-44 overflow-y-auto pr-2 border-l-2 border-amber-400 pl-3">
                    {details.description}
                  </p>
                ) : (
                  <div className="p-3 bg-stone-50 rounded-xl border border-stone-200 text-xs text-stone-600 leading-relaxed">
                    <p className="font-medium text-stone-800 mb-1">
                      Official publisher synopsis unavailable for this edition (ISBN: {details.isbn || 'N/A'}).
                    </p>
                    <p className="text-[11px] text-stone-500">
                      {details.summary || `Catalog record: ${details.title} by ${details.authors}, categorized under ${details.primary_genre}.`}
                    </p>
                  </div>
                )}
              </div>

              {/* Tags */}
              {details.tags && details.tags.length > 0 && (
                <div className="mt-4">
                  <h4 className="text-xs font-semibold text-stone-500 uppercase tracking-wider mb-1.5 flex items-center gap-1">
                    <Tag className="w-3 h-3" />
                    <span>Catalog Tags & Themes</span>
                  </h4>
                  <div className="flex flex-wrap gap-1.5">
                    {details.tags.map((t) => (
                      <span key={t} className="text-[11px] bg-stone-100 text-stone-700 px-2 py-0.5 rounded-md border border-stone-200">
                        {t}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* User Interaction Controls */}
            <div className="mt-6 pt-5 border-t border-stone-200 flex flex-col sm:flex-row gap-4 items-start sm:items-center justify-between">
              {/* 5 Star Rating control */}
              <div>
                <span className="text-xs font-bold text-stone-700 block mb-1">
                  Your Rating:
                </span>
                <div className="flex items-center gap-1">
                  {[1, 2, 3, 4, 5].map((s) => (
                    <button
                      key={s}
                      onClick={() => handleRate(s)}
                      title={ratingDescriptions[s]}
                      className={`p-1 rounded transition hover:scale-110 ${
                        rating && rating >= s ? 'text-amber-500' : 'text-stone-300 hover:text-amber-400'
                      }`}
                    >
                      <Star className={`w-6 h-6 ${rating && rating >= s ? 'fill-current' : ''}`} />
                    </button>
                  ))}
                  {rating && (
                    <span className="text-xs font-bold text-amber-800 ml-1.5">
                      {ratingDescriptions[rating] || `${rating}.0★`}
                    </span>
                  )}
                </div>
              </div>

              {/* Reading Status Selector */}
              <div>
                <span className="text-xs font-bold text-stone-700 block mb-1">
                  Reading Status:
                </span>
                <div className="inline-flex rounded-xl border border-stone-200 p-0.5 bg-stone-100 text-xs">
                  <button
                    onClick={() => handleStatusChange(status === 'saved' ? 'remove' : 'saved')}
                    className={`px-3 py-1.5 rounded-lg font-medium transition ${
                      status === 'saved' ? 'bg-white text-amber-800 shadow-xs font-bold' : 'text-stone-600 hover:text-stone-900'
                    }`}
                  >
                    Want to Read
                  </button>
                  <button
                    onClick={() => handleStatusChange(status === 'reading' ? 'remove' : 'reading')}
                    className={`px-3 py-1.5 rounded-lg font-medium transition ${
                      status === 'reading' ? 'bg-white text-indigo-800 shadow-xs font-bold' : 'text-stone-600 hover:text-stone-900'
                    }`}
                  >
                    Reading
                  </button>
                  <button
                    onClick={() => handleStatusChange(status === 'read' ? 'remove' : 'read')}
                    className={`px-3 py-1.5 rounded-lg font-medium transition ${
                      status === 'read' ? 'bg-white text-emerald-800 shadow-xs font-bold' : 'text-stone-600 hover:text-stone-900'
                    }`}
                  >
                    Finished
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Similar Books Section */}
        {similarBooks.length > 0 && (
          <div className="bg-stone-50 p-5 sm:p-6 border-t border-stone-200">
            <h4 className="text-xs font-bold uppercase tracking-wider text-stone-600 mb-3 flex items-center gap-1.5">
              <Sparkles className="w-3.5 h-3.5 text-amber-600" />
              <span>Readers Also Liked (Content Similarity)</span>
            </h4>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-3">
              {similarBooks.map((sb) => (
                <div
                  key={sb.book_id}
                  onClick={() => setActiveBook(sb)}
                  className="bg-white p-2 rounded-xl border border-stone-200 shadow-2xs hover:shadow-md cursor-pointer transition text-left"
                >
                  <div className="aspect-2/3 bg-stone-200 rounded-lg overflow-hidden mb-1.5">
                    {sb.image_url ? (
                      <img src={sb.image_url} alt={sb.title} className="w-full h-full object-cover" />
                    ) : (
                      <div className="w-full h-full p-1 bg-stone-700 text-white text-[9px] flex items-center justify-center">
                        {sb.title}
                      </div>
                    )}
                  </div>
                  <h5 className="font-serif font-bold text-xs text-stone-900 line-clamp-1">{sb.title}</h5>
                  <p className="text-[10px] text-stone-500 line-clamp-1">{sb.authors}</p>
                  {sb.similarity && (
                    <span className="text-[9px] font-bold text-amber-800 mt-1 inline-block">
                      Sim: {(sb.similarity * 100).toFixed(0)}%
                    </span>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
        </div>
      </div>
    </div>
  );
};
