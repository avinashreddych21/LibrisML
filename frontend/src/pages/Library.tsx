import React, { useState, useEffect } from 'react';
import { Bookmark, BookOpen, CheckCircle2, Star, Heart, ShoppingBag } from 'lucide-react';
import { Book } from '../types';
import { api } from '../services/api';
import { useUser } from '../context/UserContext';
import { BookCard } from '../components/BookCard';

interface LibraryProps {
  onOpenDetails: (book: Book) => void;
}

export const Library: React.FC<LibraryProps> = ({ onOpenDetails }) => {
  const { currentUser } = useUser();
  const [activeTab, setActiveTab] = useState<'saved' | 'reading' | 'read' | 'rated' | 'likes' | 'purchases'>('saved');
  const [libraryData, setLibraryData] = useState<{
    saved: Book[];
    reading: Book[];
    read: Book[];
    rated: Book[];
    likes: Book[];
    purchases: Book[];
  }>({
    saved: [],
    reading: [],
    read: [],
    rated: [],
    likes: [],
    purchases: []
  });
  const [loading, setLoading] = useState(true);

  const fetchLibrary = async () => {
    if (!currentUser) return;
    setLoading(true);
    try {
      const data = await api.getLibrary(currentUser.user_id);
      setLibraryData(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLibrary();
  }, [currentUser]);

  const tabs = [
    { id: 'saved', label: 'Want to Read', count: libraryData.saved.length, icon: Bookmark },
    { id: 'reading', label: 'Currently Reading', count: libraryData.reading.length, icon: BookOpen },
    { id: 'read', label: 'Finished', count: libraryData.read.length, icon: CheckCircle2 },
    { id: 'rated', label: 'Rated Books', count: libraryData.rated.length, icon: Star },
    { id: 'likes', label: 'Liked', count: libraryData.likes.length, icon: Heart },
    { id: 'purchases', label: 'In-App Orders', count: libraryData.purchases.length, icon: ShoppingBag },
  ];

  const currentList = libraryData[activeTab];

  return (
    <div className="space-y-8 pb-16">
      {/* Header */}
      <div>
        <h1 className="font-serif text-3xl font-bold text-stone-900">My Library</h1>
        <p className="text-sm text-stone-500 mt-1">
          Manage your personal reading collection, track reading progress, and view ratings.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-2 overflow-x-auto pb-2 border-b border-stone-200">
        {tabs.map((tab) => {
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
              <span className={`text-[10px] px-1.5 py-0.2 rounded-full ${
                isActive ? 'bg-amber-950 text-amber-200' : 'bg-stone-200 text-stone-600'
              }`}>
                {tab.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* Book Grid */}
      {loading ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="aspect-2/3 bg-stone-200 animate-pulse rounded-2xl" />
          ))}
        </div>
      ) : currentList.length > 0 ? (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-4">
          {currentList.map((b) => (
            <BookCard key={b.book_id} book={b} onOpenDetails={onOpenDetails} onRefresh={fetchLibrary} />
          ))}
        </div>
      ) : (
        <div className="text-center py-16 bg-white rounded-3xl border border-stone-200">
          <Bookmark className="w-10 h-10 text-stone-300 mx-auto mb-3" />
          <h3 className="font-serif font-bold text-lg text-stone-800">No books in this section</h3>
          <p className="text-xs text-stone-500 mt-1 max-w-sm mx-auto">
            Browse the Discover or Home tabs to add books to your personal library.
          </p>
        </div>
      )}
    </div>
  );
};

