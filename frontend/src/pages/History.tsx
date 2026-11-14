import React, { useState, useEffect } from 'react';
import { History as HistoryIcon, Calendar } from 'lucide-react';
import { Book } from '../types';
import { api } from '../services/api';
import { useUser } from '../context/UserContext';

interface HistoryProps {
  onOpenDetails: (book: Book) => void;
}

export const HistoryPage: React.FC<HistoryProps> = ({ onOpenDetails }) => {
  const { currentUser } = useUser();
  const [historyList, setHistoryList] = useState<{ id: number; book: Book; finished_at: string; notes: string }[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchHistory = async () => {
    if (!currentUser) return;
    setLoading(true);
    try {
      const data = await api.getHistory(currentUser.user_id);
      setHistoryList(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, [currentUser]);

  return (
    <div className="space-y-8 pb-16 max-w-4xl mx-auto">
      {/* Header */}
      <div>
        <h1 className="font-serif text-3xl font-bold text-stone-900">Reading History</h1>
        <p className="text-sm text-stone-500 mt-1">
          A persistent log of books you have finished reading, along with completion notes and timestamps.
        </p>
      </div>

      {/* Timeline */}
      {loading ? (
        <div className="space-y-4">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-28 bg-stone-200 animate-pulse rounded-2xl" />
          ))}
        </div>
      ) : historyList.length > 0 ? (
        <div className="relative pl-6 sm:pl-8 border-l-2 border-stone-200 space-y-8">
          {historyList.map((entry) => (
            <div key={entry.id} className="relative group">
              {/* Dot */}
              <div className="absolute -left-[31px] sm:-left-[39px] top-1.5 w-4 h-4 rounded-full bg-amber-700 border-4 border-[#fbf9f5] shadow-xs" />

              <div 
                onClick={() => onOpenDetails(entry.book)}
                className="bg-white p-5 rounded-2xl border border-stone-200/90 shadow-2xs hover:shadow-md transition cursor-pointer flex flex-col sm:flex-row gap-4 justify-between items-start sm:items-center"
              >
                <div className="flex gap-4 items-center">
                  <div className="w-14 aspect-2/3 bg-stone-100 rounded-lg overflow-hidden border border-stone-200 shrink-0">
                    {entry.book.image_url ? (
                      <img src={entry.book.image_url} alt={entry.book.title} className="w-full h-full object-cover" />
                    ) : (
                      <div className="w-full h-full p-1 bg-stone-800 text-white text-[8px] flex items-center justify-center">
                        {entry.book.title}
                      </div>
                    )}
                  </div>

                  <div>
                    <span className="text-[10px] font-bold uppercase tracking-wider text-amber-800 bg-amber-50 px-2 py-0.5 rounded">
                      {entry.book.primary_genre}
                    </span>
                    <h3 className="font-serif font-bold text-base text-stone-900 mt-1 group-hover:text-amber-800 transition">
                      {entry.book.title}
                    </h3>
                    <p className="text-xs text-stone-500">by {entry.book.authors}</p>
                    {entry.notes && (
                      <p className="text-xs text-stone-600 mt-2 italic bg-stone-50 px-3 py-1.5 rounded-lg border border-stone-100">
                        "{entry.notes}"
                      </p>
                    )}
                  </div>
                </div>

                <div className="text-left sm:text-right shrink-0">
                  <div className="flex items-center gap-1.5 text-xs text-stone-400">
                    <Calendar className="w-3.5 h-3.5" />
                    <span>{new Date(entry.finished_at).toLocaleDateString()}</span>
                  </div>
                  <span className="inline-block mt-1 text-[11px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded-full border border-emerald-200">
                    Completed
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-16 bg-white rounded-3xl border border-stone-200">
          <HistoryIcon className="w-10 h-10 text-stone-300 mx-auto mb-3" />
          <h3 className="font-serif font-bold text-lg text-stone-800">No reading history yet</h3>
          <p className="text-xs text-stone-500 mt-1 max-w-sm mx-auto">
            When you mark a book as finished in your library or book details, it appears on your timeline here.
          </p>
        </div>
      )}
    </div>
  );
};

