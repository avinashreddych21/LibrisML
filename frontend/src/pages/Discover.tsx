import React, { useState, useEffect } from 'react';
import { Search, Filter, ChevronLeft, ChevronRight, SlidersHorizontal } from 'lucide-react';
import { Book } from '../types';
import { api } from '../services/api';
import { BookCard } from '../components/BookCard';

interface DiscoverProps {
  onOpenDetails: (book: Book) => void;
}

export const Discover: React.FC<DiscoverProps> = ({ onOpenDetails }) => {
  const [books, setBooks] = useState<Book[]>([]);
  const [genres, setGenres] = useState<{ genre: string; count: number }[]>([]);
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedGenre, setSelectedGenre] = useState('');
  const [sortBy, setSortBy] = useState('popularity');
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalCount, setTotalCount] = useState(0);
  const [loading, setLoading] = useState(false);

  // Load genres
  useEffect(() => {
    const fetchGenres = async () => {
      try {
        const gList = await api.getGenres();
        setGenres(gList);
      } catch (err) {
        console.error(err);
      }
    };
    fetchGenres();
  }, []);

  // Fetch books with filters
  const fetchBooks = async () => {
    setLoading(true);
    try {
      const res = await api.getBooks({
        q: searchQuery,
        genre: selectedGenre,
        sort_by: sortBy,
        page,
        limit: 18
      });
      setBooks(res.books);
      setTotalPages(res.total_pages);
      setTotalCount(res.total);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBooks();
  }, [searchQuery, selectedGenre, sortBy, page]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchBooks();
  };

  return (
    <div className="space-y-8 pb-16">
      {/* Page Header */}
      <div>
        <h1 className="font-serif text-3xl font-bold text-stone-900">Discover Books</h1>
        <p className="text-sm text-stone-500 mt-1">
          Explore all 10,000 titles from the Goodbooks-10k collection. Search, filter, and interact with the dataset.
        </p>
      </div>

      {/* Search and Filters Bar */}
      <div className="bg-white p-5 rounded-2xl border border-stone-200 shadow-2xs space-y-4">
        <div className="flex flex-col md:flex-row gap-3 items-center justify-between">
          {/* Search Box */}
          <form onSubmit={handleSearchSubmit} className="relative w-full md:w-96">
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-stone-400" />
            <input
              type="text"
              placeholder="Search by book title or author..."
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setPage(1);
              }}
              className="w-full pl-10 pr-4 py-2 bg-stone-50 border border-stone-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-amber-500 focus:bg-white transition"
            />
          </form>

          {/* Sort Dropdown */}
          <div className="flex items-center gap-2 w-full md:w-auto justify-end">
            <SlidersHorizontal className="w-4 h-4 text-stone-400" />
            <span className="text-xs font-medium text-stone-500">Sort by:</span>
            <select
              value={sortBy}
              onChange={(e) => {
                setSortBy(e.target.value);
                setPage(1);
              }}
              className="bg-stone-50 border border-stone-200 text-stone-800 text-xs font-semibold py-2 px-3 rounded-xl focus:outline-none focus:ring-2 focus:ring-amber-500 cursor-pointer"
            >
              <option value="popularity">Popularity (Bayesian WR)</option>
              <option value="rating">Average Rating (Highest)</option>
              <option value="votes">Review Count (Most Rated)</option>
              <option value="year_newest">Publication Year (Newest)</option>
              <option value="year_oldest">Publication Year (Oldest)</option>
              <option value="title">Title (A - Z)</option>
            </select>
          </div>
        </div>

        {/* Genre Filter Pills */}
        <div className="flex items-center gap-2 overflow-x-auto pb-1 pt-1 scrollbar-thin">
          <button
            onClick={() => {
              setSelectedGenre('');
              setPage(1);
            }}
            className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
              selectedGenre === ''
                ? 'bg-amber-800 text-white shadow-xs'
                : 'bg-stone-100 text-stone-600 hover:bg-stone-200'
            }`}
          >
            All Genres
          </button>
          {genres.map((g) => (
            <button
              key={g.genre}
              onClick={() => {
                setSelectedGenre(g.genre);
                setPage(1);
              }}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
                selectedGenre === g.genre
                  ? 'bg-amber-800 text-white shadow-xs'
                  : 'bg-stone-100 text-stone-600 hover:bg-stone-200'
              }`}
            >
              {g.genre} <span className="text-[10px] opacity-70">({g.count})</span>
            </button>
          ))}
        </div>
      </div>

      {/* Results Header */}
      <div className="flex items-center justify-between text-xs text-stone-500">
        <span>Showing {books.length} of {totalCount.toLocaleString()} books</span>
        <span>Page {page} of {totalPages}</span>
      </div>

      {/* Book Grid */}
      {loading ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
          {[...Array(12)].map((_, i) => (
            <div key={i} className="aspect-2/3 bg-stone-200 animate-pulse rounded-2xl" />
          ))}
        </div>
      ) : books.length > 0 ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
          {books.map((b) => (
            <BookCard key={b.book_id} book={b} onOpenDetails={onOpenDetails} onRefresh={fetchBooks} />
          ))}
        </div>
      ) : (
        <div className="text-center py-16 bg-white rounded-3xl border border-stone-200">
          <Filter className="w-10 h-10 text-stone-300 mx-auto mb-3" />
          <h3 className="font-serif font-bold text-lg text-stone-800">No books found</h3>
          <p className="text-xs text-stone-500 mt-1 max-w-sm mx-auto">
            Try adjusting your search keywords or clearing genre filters.
          </p>
        </div>
      )}

      {/* Pagination Controls */}
      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-3 pt-6">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="p-2 rounded-xl border border-stone-300 bg-white text-stone-700 hover:bg-stone-50 disabled:opacity-40 disabled:cursor-not-allowed transition"
          >
            <ChevronLeft className="w-5 h-5" />
          </button>

          <span className="text-xs font-semibold text-stone-700">
            Page {page} of {totalPages}
          </span>

          <button
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            disabled={page === totalPages}
            className="p-2 rounded-xl border border-stone-300 bg-white text-stone-700 hover:bg-stone-50 disabled:opacity-40 disabled:cursor-not-allowed transition"
          >
            <ChevronRight className="w-5 h-5" />
          </button>
        </div>
      )}
    </div>
  );
};

