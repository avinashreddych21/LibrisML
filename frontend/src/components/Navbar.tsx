import React from 'react';
import { BookOpen, Sparkles, Compass, Library, History, BarChart2, User, RotateCcw } from 'lucide-react';
import { useUser } from '../context/UserContext';

interface NavbarProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({ activeTab, setActiveTab }) => {
  const { users, currentUser, setCurrentUserId, resetAllDemoData } = useUser();

  const navItems = [
    { id: 'home', label: 'Home', icon: BookOpen },
    { id: 'discover', label: 'Discover Books', icon: Compass },
    { id: 'foryou', label: 'For You', icon: Sparkles },
    { id: 'library', label: 'My Library', icon: Library },
    { id: 'history', label: 'Reading History', icon: History },
    { id: 'insights', label: 'ML Insights & Demo', icon: BarChart2 },
    { id: 'profile', label: 'Profile', icon: User },
  ];

  return (
    <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-stone-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex items-center justify-between h-16">
          {/* Logo */}
          <div 
            onClick={() => setActiveTab('home')}
            className="flex items-center gap-3 cursor-pointer group"
          >
            <div className="w-10 h-10 rounded-xl bg-amber-700 text-white flex items-center justify-center shadow-md group-hover:bg-amber-800 transition">
              <BookOpen className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="font-serif font-bold text-xl text-stone-900 tracking-tight">LibrisML</span>
                <span className="text-[10px] font-semibold tracking-wider uppercase px-1.5 py-0.5 rounded bg-amber-100 text-amber-800">RecSys</span>
              </div>
              <p className="text-[11px] text-stone-500 font-sans hidden sm:block">Goodbooks-10k Recommender</p>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="hidden md:flex items-center gap-1">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`flex items-center gap-2 px-3 py-2 rounded-lg text-sm font-medium transition ${
                    isActive
                      ? 'bg-amber-50 text-amber-900 font-semibold shadow-xs'
                      : 'text-stone-600 hover:text-stone-900 hover:bg-stone-100'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-amber-700' : 'text-stone-400'}`} />
                  {item.label}
                </button>
              );
            })}
          </nav>

          {/* User Switcher Dropdown & Reset */}
          <div className="flex items-center gap-3">
            <div className="flex items-center gap-2 bg-stone-100 p-1 rounded-xl border border-stone-200">
              <span className="text-xs font-medium text-stone-500 pl-2 hidden lg:inline">Active User:</span>
              <select
                value={currentUser?.user_id || 'avinash'}
                onChange={(e) => setCurrentUserId(e.target.value)}
                className="bg-white text-stone-800 text-xs font-semibold py-1.5 px-2.5 rounded-lg border border-stone-300 shadow-2xs focus:outline-none focus:ring-2 focus:ring-amber-500 cursor-pointer"
              >
                {users.map((u) => (
                  <option key={u.user_id} value={u.user_id}>
                    {u.name} {u.user_id === 'avinash' ? '(Active Profile)' : u.user_id === 'aarav' ? '(Sci-Fi)' : u.user_id === 'priya' ? '(Romance)' : '(Cold-Start)'}
                  </option>
                ))}
              </select>
            </div>

            <button
              onClick={() => {
                if (window.confirm("Reset demo data to initial state? This resets Aarav's and Priya's ratings.")) {
                  resetAllDemoData();
                }
              }}
              title="Reset Demo Data"
              className="p-2 text-stone-400 hover:text-stone-700 hover:bg-stone-100 rounded-lg transition"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Mobile Navigation bar */}
        <div className="md:hidden flex items-center justify-around py-2 border-t border-stone-100 overflow-x-auto gap-2">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`flex flex-col items-center gap-1 px-2.5 py-1 text-[11px] font-medium rounded-lg whitespace-nowrap ${
                  isActive ? 'text-amber-800 font-semibold' : 'text-stone-500'
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? 'text-amber-700' : 'text-stone-400'}`} />
                {item.label}
              </button>
            );
          })}
        </div>
      </div>
    </header>
  );
};

