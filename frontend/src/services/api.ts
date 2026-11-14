import { Book, User, UserProfileSummary, EvaluationData, SimulationResult, UserActivityEvent, UserInsights } from '../types';

const BASE_URL = '/api';

export const api = {
  // Books
  getBooks: async (params: { q?: string; genre?: string; sort_by?: string; page?: number; limit?: number }) => {
    const query = new URLSearchParams();
    if (params.q) query.append('q', params.q);
    if (params.genre) query.append('genre', params.genre);
    if (params.sort_by) query.append('sort_by', params.sort_by);
    if (params.page) query.append('page', params.page.toString());
    if (params.limit) query.append('limit', params.limit.toString());

    const res = await fetch(`${BASE_URL}/books?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch books');
    return res.json() as Promise<{
      total: number;
      page: number;
      limit: number;
      total_pages: number;
      books: Book[];
    }>;
  },

  getGenres: async () => {
    const res = await fetch(`${BASE_URL}/books/genres`);
    if (!res.ok) throw new Error('Failed to fetch genres');
    return res.json() as Promise<{ genre: string; count: number }[]>;
  },

  getBookDetails: async (bookId: number) => {
    const res = await fetch(`${BASE_URL}/books/${bookId}`);
    if (!res.ok) throw new Error('Failed to fetch book details');
    return res.json() as Promise<{ book: Book; similar_books: Book[] }>;
  },

  // Users
  getUsers: async () => {
    const res = await fetch(`${BASE_URL}/users`);
    if (!res.ok) throw new Error('Failed to fetch users');
    return res.json() as Promise<User[]>;
  },

  getUserProfile: async (userId: string) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/profile`);
    if (!res.ok) throw new Error('Failed to fetch user profile');
    return res.json() as Promise<{ user: User; profile_summary: UserProfileSummary }>;
  },

  updatePreferences: async (userId: string, favoriteGenres: string[], favoriteAuthors: string[]) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/preferences`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ favorite_genres: favoriteGenres, favorite_authors: favoriteAuthors })
    });
    if (!res.ok) throw new Error('Failed to update preferences');
    return res.json();
  },

  resetDemoData: async () => {
    const res = await fetch(`${BASE_URL}/users/reset-demo`, { method: 'POST' });
    if (!res.ok) throw new Error('Failed to reset demo data');
    return res.json();
  },

  // Recommendations
  getForYou: async (userId: string, algorithm: string = 'hybrid', alpha: number = 0.5, limit: number = 10) => {
    const query = new URLSearchParams({ algorithm, alpha: alpha.toString(), limit: limit.toString() });
    const res = await fetch(`${BASE_URL}/recommendations/${userId}/for-you?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch personalized recommendations');
    return res.json() as Promise<{
      user_id: string;
      algorithm: string;
      alpha: number | null;
      count: number;
      recommendations: Book[];
    }>;
  },

  getBecauseYouLiked: async (userId: string, bookId?: number, limit: number = 6) => {
    const query = new URLSearchParams({ limit: limit.toString() });
    if (bookId) query.append('book_id', bookId.toString());
    const res = await fetch(`${BASE_URL}/recommendations/${userId}/because-you-liked?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch because you liked recommendations');
    return res.json() as Promise<{ source_book: Book; recommendations: Book[] }>;
  },

  getPopular: async (userId: string, genre?: string, limit: number = 10) => {
    const query = new URLSearchParams({ limit: limit.toString() });
    if (genre) query.append('genre', genre);
    const res = await fetch(`${BASE_URL}/recommendations/${userId}/popular?${query.toString()}`);
    if (!res.ok) throw new Error('Failed to fetch popular books');
    return res.json() as Promise<{ user_id: string; genre: string; recommendations: Book[] }>;
  },

  getDiscoverNew: async (userId: string, limit: number = 6) => {
    const res = await fetch(`${BASE_URL}/recommendations/${userId}/discover-new?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch serendipitous recommendations');
    return res.json() as Promise<{ user_id: string; recommendations: Book[] }>;
  },

  // Interactions & Library
  submitRating: async (userId: string, bookId: number, rating: number) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/ratings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ book_id: bookId, rating })
    });
    if (!res.ok) throw new Error('Failed to submit rating');
    return res.json();
  },

  getLibrary: async (userId: string) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/library`);
    if (!res.ok) throw new Error('Failed to fetch library');
    return res.json() as Promise<{
      saved: Book[];
      reading: Book[];
      read: Book[];
      rated: Book[];
      likes: Book[];
      purchases: Book[];
    }>;
  },

  updateLibrary: async (userId: string, bookId: number, status: 'saved' | 'reading' | 'read' | 'remove') => {
    const res = await fetch(`${BASE_URL}/users/${userId}/library`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ book_id: bookId, status })
    });
    if (!res.ok) throw new Error('Failed to update library status');
    return res.json();
  },

  logInteraction: async (userId: string, bookId: number, action: 'like' | 'dislike' | 'view' | 'purchase', weight?: number) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/interactions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ book_id: bookId, action, weight })
    });
    if (!res.ok) throw new Error('Failed to log interaction');
    return res.json();
  },

  getHistory: async (userId: string) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/history`);
    if (!res.ok) throw new Error('Failed to fetch history');
    return res.json() as Promise<{ id: number; book: Book; finished_at: string; notes: string }[]>;
  },

  addHistory: async (userId: string, bookId: number, notes?: string) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/history`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ book_id: bookId, notes })
    });
    if (!res.ok) throw new Error('Failed to record reading history');
    return res.json();
  },

  // Analytics
  getEvaluationMetrics: async () => {
    const res = await fetch(`${BASE_URL}/analytics/evaluation`);
    if (!res.ok) throw new Error('Failed to fetch evaluation metrics');
    return res.json() as Promise<EvaluationData>;
  },

  compareAlgorithms: async (userId: string) => {
    const res = await fetch(`${BASE_URL}/analytics/compare/${userId}`);
    if (!res.ok) throw new Error('Failed to compare algorithms');
    return res.json() as Promise<{
      user_id: string;
      algorithms: {
        popularity: { name: string; description: string; books: Book[] };
        content: { name: string; description: string; books: Book[] };
        collaborative: { name: string; description: string; books: Book[] };
        hybrid: { name: string; description: string; books: Book[] };
      };
      overlap_matrix: Record<string, Record<string, number>>;
      total_unique_books_recommended: number;
      catalogue_diversity_summary: string;
    }>;
  },

  simulateInteraction: async (userId: string, bookId: number, rating: number) => {
    const res = await fetch(`${BASE_URL}/analytics/simulate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: userId, book_id: bookId, rating })
    });
    if (!res.ok) throw new Error('Failed to simulate interaction');
    return res.json() as Promise<SimulationResult>;
  },

  // Behavioral signals and tracking (Section 5)
  toggleLike: async (userId: string, bookId: number) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/toggle-like`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ book_id: bookId })
    });
    if (!res.ok) throw new Error('Failed to toggle like');
    return res.json() as Promise<{ liked: boolean; message: string; book_id: number }>;
  },

  dislikeRecommendation: async (userId: string, bookId: number) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/dislike`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ book_id: bookId })
    });
    if (!res.ok) throw new Error('Failed to dislike recommendation');
    return res.json() as Promise<{ disliked: boolean; message: string; book_id: number }>;
  },

  undoDislike: async (userId: string, bookId: number) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/dislike/${bookId}`, {
      method: 'DELETE'
    });
    if (!res.ok) throw new Error('Failed to undo dislike');
    return res.json();
  },

  recordViewingDuration: async (userId: string, bookId: number, durationSeconds: number) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/interactions/view-duration`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ book_id: bookId, duration_seconds: durationSeconds })
    });
    if (!res.ok) throw new Error('Failed to record viewing duration');
    return res.json() as Promise<{ recorded: boolean; action: string; weight: number }>;
  },

  getActivity: async (userId: string, limit: number = 15) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/activity?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch activity');
    return res.json() as Promise<UserActivityEvent[]>;
  },

  getUserInsights: async (userId: string) => {
    const res = await fetch(`${BASE_URL}/users/${userId}/insights`);
    if (!res.ok) throw new Error('Failed to fetch insights');
    return res.json() as Promise<UserInsights>;
  },

  refreshRecommendations: async (userId: string, algorithm: string = 'hybrid', alpha: number = 0.5) => {
    const res = await fetch(`${BASE_URL}/recommendations/${userId}/refresh?algorithm=${algorithm}&alpha=${alpha}`, {
      method: 'POST'
    });
    if (!res.ok) throw new Error('Failed to refresh recommendations');
    return res.json() as Promise<{
      user_id: string;
      algorithm: string;
      refreshed_at: string;
      count: number;
      recommendations: Book[];
      message: string;
    }>;
  }
};

