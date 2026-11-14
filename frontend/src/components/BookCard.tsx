import React, { useState } from 'react';
import { Star, Bookmark, Heart, Info, Sparkles, ThumbsDown } from 'lucide-react';
import { Book } from '../types';
import { api } from '../services/api';
import { useUser } from '../context/UserContext';

interface BookCardProps {
  book: Book;
  onOpenDetails: (book: Book) => void;
  onRefresh?: () => void;
}

export const BookCard: React.FC<BookCardProps> = ({ book, onOpenDetails, onRefresh }) => {
  const { currentUser, refreshUserProfile } = useUser();
  const [imgError, setImgError] = useState(false);
  const [showWhy, setShowWhy] = useState(false);
  const [saved, setSaved] = useState(book.library_status === 'saved');
  const [liked, setLiked] = useState(book.is_liked || false);
  const [disliked, setDisliked] = useState(book.is_disliked || false);
  const [userRating, setUserRating] = useState<number | null>(book.user_rating || null);
  const [showRatingMenu, setShowRatingMenu] = useState(false);

  const handleSave = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!currentUser) return;
    try {
      const nextStatus = saved ? 'remove' : 'saved';
      await api.updateLibrary(currentUser.user_id, book.book_id, nextStatus as any);
      setSaved(!saved);
      refreshUserProfile();
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error(err);
    }
  };

  const handleLike = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!currentUser) return;
    try {
      const res = await api.toggleLike(currentUser.user_id, book.book_id);
      setLiked(res.liked);
      if (res.liked) setDisliked(false);
      refreshUserProfile();
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDislike = async (e: React.MouseEvent) => {
    e.stopPropagation();
    if (!currentUser) return;
    try {
      if (disliked) {
        await api.undoDislike(currentUser.user_id, book.book_id);
        setDisliked(false);
      } else {
        await api.dislikeRecommendation(currentUser.user_id, book.book_id);
        setDisliked(true);
        setLiked(false);
      }
      refreshUserProfile();
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error(err);
    }
  };

  const handleRate = async (e: React.MouseEvent, rating: number) => {
    e.stopPropagation();
    if (!currentUser) return;
    try {
      await api.submitRating(currentUser.user_id, book.book_id, rating);
      setUserRating(rating);
      setShowRatingMenu(false);
      refreshUserProfile();
      if (onRefresh) onRefresh();
    } catch (err) {
      console.error(err);
    }
  };

  const getGenreColor = (genre: string) => {
    const map: Record<string, string> = {
      'Science Fiction': 'from-indigo-800 to-slate-900',
      'Fantasy': 'from-purple-800 to-indigo-950',
      'Romance': 'from-rose-700 to-amber-900',
      'Mystery & Thriller': 'from-zinc-800 to-neutral-950',
      'Classics': 'from-amber-800 to-stone-900',
      'History & Biography': 'from-amber-900 to-yellow-950',
      'Young Adult': 'from-teal-700 to-cyan-900',
    };
    return map[genre] || 'from-stone-700 to-stone-900';
  };

  const summarySnippet = book.summary || book.description || (
    book.tags && book.tags.length > 0
      ? `Themes: ${book.tags.slice(0, 3).join(', ')}.`
      : `Acclaimed work in ${book.primary_genre}.`
  );

  return (
    <div 
      onClick={() => onOpenDetails(book)}
      className="group relative flex flex-col bg-white rounded-2xl border border-stone-200/80 shadow-xs hover:shadow-xl hover:-translate-y-1 transition duration-200 overflow-hidden cursor-pointer"
    >
      {/* Cover Image & Score Badge */}
      <div className="relative aspect-2/3 w-full bg-stone-100 overflow-hidden">
        {!imgError && book.image_url ? (
          <img
            src={book.image_url}
            alt={book.title}
            onError={() => setImgError(true)}
            className="w-full h-full object-cover group-hover:scale-105 transition duration-300"
          />
        ) : (
          <div className={`w-full h-full p-4 flex flex-col justify-between bg-gradient-to-br ${getGenreColor(book.primary_genre)} text-white`}>
            <div>
              <span className="text-[10px] uppercase font-bold tracking-widest text-amber-300">
                {book.primary_genre}
              </span>
              <h4 className="mt-2 font-serif font-bold text-sm leading-snug line-clamp-3">
                {book.title}
              </h4>
            </div>
            <div>
              <p className="text-xs text-stone-300 line-clamp-1 italic">{book.authors}</p>
              <div className="mt-2 pt-2 border-t border-white/20 flex items-center justify-between text-[11px] text-stone-300">
                <span>{book.original_publication_year}</span>
                <span className="flex items-center gap-1 font-semibold text-amber-300">
                  ★ {book.average_rating.toFixed(1)}
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Algorithm Score Badge */}
        {book.score !== undefined && (
          <div className="absolute top-2.5 left-2.5 flex items-center gap-1 bg-stone-900/85 backdrop-blur text-white text-[11px] font-semibold px-2 py-0.5 rounded-md shadow-sm">
            <Sparkles className="w-3 h-3 text-amber-400" />
            <span>
              {book.algorithm === 'Collaborative Filtering'
                ? `${book.score.toFixed(1)}★`
                : book.algorithm === 'Hybrid Recommender'
                ? `${Math.round(book.score * 100)}% match`
                : `${(book.score).toFixed(2)}`}
            </span>
          </div>
        )}

        {/* Quick action buttons floating on top right */}
        <div className="absolute top-2.5 right-2.5 flex flex-col gap-1.5 opacity-0 group-hover:opacity-100 transition duration-150">
          <button
            onClick={handleSave}
            title={saved ? 'Remove from library' : 'Save to library'}
            className={`p-1.5 rounded-full backdrop-blur transition shadow-md ${
              saved ? 'bg-amber-600 text-white' : 'bg-white/90 text-stone-700 hover:bg-white hover:text-amber-700'
            }`}
          >
            <Bookmark className="w-4 h-4" />
          </button>

          <button
            onClick={handleLike}
            title={liked ? 'Liked' : 'Like book'}
            className={`p-1.5 rounded-full backdrop-blur transition shadow-md ${
              liked ? 'bg-rose-600 text-white' : 'bg-white/90 text-stone-700 hover:bg-white hover:text-rose-600'
            }`}
          >
            <Heart className={`w-4 h-4 ${liked ? 'fill-current' : ''}`} />
          </button>

          <button
            onClick={handleDislike}
            title={disliked ? 'Undo dislike' : 'Dislike this recommendation'}
            className={`p-1.5 rounded-full backdrop-blur transition shadow-md ${
              disliked ? 'bg-stone-900 text-rose-400' : 'bg-white/90 text-stone-700 hover:bg-white hover:text-rose-700'
            }`}
          >
            <ThumbsDown className={`w-3.5 h-3.5 ${disliked ? 'fill-current' : ''}`} />
          </button>
        </div>

        {/* User rating pill if already rated */}
        {userRating && (
          <div className="absolute bottom-2 left-2 bg-amber-500 text-white font-bold text-[11px] px-2 py-0.5 rounded-md shadow-md flex items-center gap-1">
            <Star className="w-3 h-3 fill-current" />
            <span>Your rating: {userRating}★</span>
          </div>
        )}
      </div>

      {/* Book Info & Summary */}
      <div className="p-3.5 flex flex-col flex-1 justify-between gap-2">
        <div>
          <div className="flex items-center gap-1.5 text-[11px] text-stone-500 mb-1">
            <span className="font-semibold text-amber-800 bg-amber-50 px-1.5 py-0.5 rounded">
              {book.primary_genre}
            </span>
            <span>•</span>
            <span>{book.original_publication_year}</span>
          </div>

          <h3 className="font-serif font-bold text-sm text-stone-900 line-clamp-1 group-hover:text-amber-800 transition">
            {book.title}
          </h3>

          <p className="text-xs text-stone-500 line-clamp-1 mt-0.5">
            {book.authors}
          </p>

          {/* Book Summary Snippet */}
          <p className="text-[11px] text-stone-600 line-clamp-2 mt-1.5 leading-snug">
            {summarySnippet}
          </p>
        </div>

        {/* Rating row & Explain trigger */}
        <div className="pt-2 border-t border-stone-100 flex items-center justify-between text-xs">
          <div className="flex items-center gap-1 text-stone-700 font-semibold">
            <Star className="w-3.5 h-3.5 fill-amber-400 text-amber-400" />
            <span>{book.average_rating.toFixed(2)}</span>
            <span className="text-[10px] text-stone-400 font-normal">
              ({(book.ratings_count > 1000 ? `${(book.ratings_count / 1000).toFixed(0)}k` : book.ratings_count)})
            </span>
          </div>

          {/* Why this book button */}
          {book.explanation && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                setShowWhy(!showWhy);
              }}
              className="flex items-center gap-1 text-[11px] font-medium text-amber-800 hover:text-amber-950 hover:bg-amber-50 px-2 py-1 rounded transition"
            >
              <Info className="w-3 h-3" />
              <span>Why this?</span>
            </button>
          )}
        </div>

        {/* Rating dropdown control */}
        <div className="relative mt-1" onClick={(e) => e.stopPropagation()}>
          <button
            onClick={() => setShowRatingMenu(!showRatingMenu)}
            className="w-full py-1 px-2 border border-stone-200 rounded-lg text-[11px] font-medium text-stone-600 hover:bg-stone-50 flex items-center justify-center gap-1 transition"
          >
            <Star className="w-3 h-3 text-amber-500" />
            {userRating ? `Change rating (${userRating}★)` : 'Rate this book'}
          </button>

          {showRatingMenu && (
            <div className="absolute bottom-full left-0 right-0 mb-1 bg-white border border-stone-200 rounded-xl shadow-lg p-2 z-30 flex items-center justify-around">
              {[1, 2, 3, 4, 5].map((star) => (
                <button
                  key={star}
                  onClick={(e) => handleRate(e, star)}
                  className="flex flex-col items-center hover:scale-125 transition p-1 text-stone-400 hover:text-amber-500"
                >
                  <Star className={`w-5 h-5 ${userRating && userRating >= star ? 'fill-amber-400 text-amber-400' : ''}`} />
                  <span className="text-[10px] font-bold mt-0.5">{star}</span>
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Explainability drawer */}
        {showWhy && book.explanation && (
          <div 
            onClick={(e) => e.stopPropagation()}
            className="mt-2 p-2.5 bg-amber-50/90 border border-amber-200 rounded-xl text-[11px] text-amber-950 flex flex-col gap-1.5"
          >
            <div className="flex items-center justify-between font-bold text-amber-900">
              <span className="flex items-center gap-1">
                <Sparkles className="w-3 h-3 text-amber-600" />
                <span>Recommendation Signal</span>
              </span>
              <span className="text-[10px] uppercase tracking-wider text-amber-700 bg-amber-100 px-1 rounded">
                {book.algorithm || 'Model Signal'}
              </span>
            </div>
            <p className="leading-relaxed">{book.explanation}</p>
          </div>
        )}

        {/* View Details link */}
        <div className="pt-1.5 border-t border-stone-100 flex items-center justify-end text-[11px] text-amber-800 font-semibold group-hover:underline">
          <span>View Details & Similar →</span>
        </div>
      </div>
    </div>
  );
};
