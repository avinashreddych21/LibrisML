import React, { useState, useEffect } from 'react';
import { Check, RotateCcw, Save } from 'lucide-react';
import { useUser } from '../context/UserContext';
import { api } from '../services/api';

const AVAILABLE_GENRES = [
  "Science Fiction",
  "Fantasy",
  "Romance",
  "Mystery & Thriller",
  "Classics",
  "Young Adult",
  "Non-Fiction",
  "History & Biography",
  "Horror",
  "Philosophy & Psychology",
  "Comics & Graphic Novels",
  "Science & Technology"
];

const AVAILABLE_AUTHORS = [
  "George Orwell",
  "Frank Herbert",
  "Isaac Asimov",
  "Jane Austen",
  "Gillian Flynn",
  "J.K. Rowling",
  "J.R.R. Tolkien",
  "Stephen King",
  "Agatha Christie",
  "John Green",
  "Arthur Conan Doyle",
  "Neil Gaiman"
];

export const ProfilePage: React.FC = () => {
  const { currentUser, profileSummary, refreshUserProfile, resetAllDemoData } = useUser();
  const [selectedGenres, setSelectedGenres] = useState<string[]>([]);
  const [selectedAuthors, setSelectedAuthors] = useState<string[]>([]);
  const [savedSuccess, setSavedSuccess] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (profileSummary) {
      setSelectedGenres(profileSummary.favorite_genres || []);
      setSelectedAuthors(profileSummary.favorite_authors || []);
    }
  }, [profileSummary]);

  const toggleGenre = (genre: string) => {
    setSelectedGenres((prev) =>
      prev.includes(genre) ? prev.filter((g) => g !== genre) : [...prev, genre]
    );
  };

  const toggleAuthor = (author: string) => {
    setSelectedAuthors((prev) =>
      prev.includes(author) ? prev.filter((a) => a !== author) : [...prev, author]
    );
  };

  const handleSave = async () => {
    if (!currentUser) return;
    setSaving(true);
    try {
      await api.updatePreferences(currentUser.user_id, selectedGenres, selectedAuthors);
      await refreshUserProfile();
      setSavedSuccess(true);
      setTimeout(() => setSavedSuccess(false), 3000);
    } catch (err) {
      console.error(err);
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-8 pb-16 max-w-4xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="font-serif text-3xl font-bold text-stone-900">
          Profile & Reading Preferences
        </h1>
        <p className="text-sm text-stone-500 mt-1">
          Customize your favorite genres and authors to guide content-based filtering and cold-start recommendations.
        </p>
      </div>

      {/* User Card */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-stone-200 shadow-2xs flex flex-col sm:flex-row gap-6 items-center sm:items-start">
        <div className="w-20 h-20 rounded-2xl overflow-hidden bg-amber-100 border border-stone-200 shrink-0">
          <img src={currentUser?.avatar} alt={currentUser?.name} className="w-full h-full object-cover" />
        </div>

        <div className="flex-1 text-center sm:text-left">
          <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2">
            <h2 className="font-serif text-xl font-bold text-stone-900">{currentUser?.name}</h2>
            <span className="text-[11px] font-mono font-semibold px-2 py-0.5 rounded bg-stone-100 text-stone-600">
              ID: {currentUser?.user_id}
            </span>
          </div>

          <p className="text-xs text-stone-500 mt-1">{currentUser?.bio}</p>

          <div className="mt-4 flex flex-wrap gap-4 justify-center sm:justify-start text-xs text-stone-600">
            <div>
              <span className="font-bold text-stone-900">{profileSummary?.total_ratings || 0}</span> Books Rated
            </div>
            <div>
              <span className="font-bold text-stone-900">{profileSummary?.total_saved || 0}</span> Want to Read
            </div>
            <div>
              <span className="font-bold text-stone-900">{profileSummary?.total_read || 0}</span> Finished
            </div>
          </div>
        </div>

        <button
          onClick={() => {
            if (window.confirm('Reset demo accounts and ratings to initial state?')) {
              resetAllDemoData();
            }
          }}
          className="px-3.5 py-2 text-xs font-semibold text-stone-600 hover:text-stone-900 bg-stone-100 hover:bg-stone-200 rounded-xl transition flex items-center gap-1.5 shrink-0"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Reset Demo Data</span>
        </button>
      </div>

      {/* Preference Selection Form */}
      <div className="bg-white p-6 sm:p-8 rounded-3xl border border-stone-200 shadow-2xs space-y-6">
        {/* Favorite Genres */}
        <div>
          <label className="text-xs font-bold uppercase tracking-wider text-stone-700 block mb-2">
            Favorite Genres (Content-Based Prior Vector):
          </label>
          <p className="text-xs text-stone-400 mb-3">
            Selecting genres initialises your preference profile vector before you submit ratings.
          </p>

          <div className="flex flex-wrap gap-2">
            {AVAILABLE_GENRES.map((genre) => {
              const isSelected = selectedGenres.includes(genre);
              return (
                <button
                  key={genre}
                  onClick={() => toggleGenre(genre)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition flex items-center gap-1.5 ${
                    isSelected
                      ? 'bg-amber-800 text-white shadow-xs'
                      : 'bg-stone-100 text-stone-700 hover:bg-stone-200'
                  }`}
                >
                  {isSelected && <Check className="w-3.5 h-3.5" />}
                  <span>{genre}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Favorite Authors */}
        <div className="pt-4 border-t border-stone-100">
          <label className="text-xs font-bold uppercase tracking-wider text-stone-700 block mb-2">
            Favorite Authors:
          </label>
          <p className="text-xs text-stone-400 mb-3">
            Gives higher cosine similarity weight to works written by your preferred authors.
          </p>

          <div className="flex flex-wrap gap-2">
            {AVAILABLE_AUTHORS.map((author) => {
              const isSelected = selectedAuthors.includes(author);
              return (
                <button
                  key={author}
                  onClick={() => toggleAuthor(author)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition flex items-center gap-1.5 ${
                    isSelected
                      ? 'bg-indigo-800 text-white shadow-xs'
                      : 'bg-stone-100 text-stone-700 hover:bg-stone-200'
                  }`}
                >
                  {isSelected && <Check className="w-3.5 h-3.5" />}
                  <span>{author}</span>
                </button>
              );
            })}
          </div>
        </div>

        {/* Save Button */}
        <div className="pt-4 border-t border-stone-100 flex items-center justify-between">
          <div>
            {savedSuccess && (
              <span className="text-xs font-bold text-emerald-700 flex items-center gap-1">
                <Check className="w-4 h-4" />
                <span>Preferences updated & recommender re-tuned!</span>
              </span>
            )}
          </div>

          <button
            onClick={handleSave}
            disabled={saving}
            className="px-6 py-2.5 rounded-xl bg-amber-700 hover:bg-amber-800 text-white font-bold text-xs flex items-center gap-2 shadow-xs transition"
          >
            <Save className="w-4 h-4" />
            <span>{saving ? 'Saving...' : 'Save Preferences'}</span>
          </button>
        </div>
      </div>
    </div>
  );
};

