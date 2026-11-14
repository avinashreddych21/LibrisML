import React, { useState } from 'react';
import { UserProvider } from './context/UserContext';
import { Navbar } from './components/Navbar';
import { BookModal } from './components/BookModal';
import { Home } from './pages/Home';
import { Discover } from './pages/Discover';
import { ForYou } from './pages/ForYou';
import { Library } from './pages/Library';
import { HistoryPage } from './pages/History';
import { Insights } from './pages/Insights';
import { ProfilePage } from './pages/Profile';
import { Book } from './types';
import { BookOpen } from 'lucide-react';

function AppContent() {
  const [activeTab, setActiveTab] = useState<string>('home');
  const [selectedBook, setSelectedBook] = useState<Book | null>(null);

  const handleOpenDetails = (book: Book) => {
    setSelectedBook(book);
  };

  const handleCloseModal = () => {
    setSelectedBook(null);
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#fbf9f5] text-stone-900 selection:bg-amber-100 selection:text-amber-900">
      {/* Navigation Header */}
      <Navbar activeTab={activeTab} setActiveTab={setActiveTab} />

      {/* Main Container */}
      <main className="flex-1 max-w-7xl w-full mx-auto px-4 sm:px-6 lg:px-8 pt-8">
        {activeTab === 'home' && <Home onOpenDetails={handleOpenDetails} onNavigate={setActiveTab} />}
        {activeTab === 'discover' && <Discover onOpenDetails={handleOpenDetails} />}
        {activeTab === 'foryou' && <ForYou onOpenDetails={handleOpenDetails} />}
        {activeTab === 'library' && <Library onOpenDetails={handleOpenDetails} />}
        {activeTab === 'history' && <HistoryPage onOpenDetails={handleOpenDetails} />}
        {activeTab === 'insights' && <Insights onOpenDetails={handleOpenDetails} />}
        {activeTab === 'profile' && <ProfilePage />}
      </main>

      {/* Global Book Details Modal */}
      {selectedBook && (
        <BookModal book={selectedBook} onClose={handleCloseModal} />
      )}

      {/* Footer */}
      <footer className="mt-auto border-t border-stone-200/80 bg-white py-8 text-xs text-stone-500">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-lg bg-amber-800 text-white flex items-center justify-center">
              <BookOpen className="w-3.5 h-3.5" />
            </div>
            <span className="font-serif font-bold text-stone-800">LibrisML</span>
            <span>— Personalized Book Recommendation System using Machine Learning</span>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-4 text-[11px] text-stone-400">
            <span>Dataset: Goodbooks-10k (10,000 Books, 6M Ratings)</span>
            <span>•</span>
            <span>Algorithms: Content-Based, Item-CF, Bayesian WR, Hybrid Blend</span>
            <span>•</span>
            <span>CSE303 Machine Learning Project</span>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <UserProvider>
      <AppContent />
    </UserProvider>
  );
}
