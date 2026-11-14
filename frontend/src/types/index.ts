export interface Book {
  book_id: number;
  goodreads_book_id: number;
  title: string;
  authors: string;
  original_publication_year: number;
  average_rating: number;
  ratings_count: number;
  weighted_rating: number;
  primary_genre: string;
  genres: string[];
  tags: string[];
  image_url: string;
  small_image_url: string;
  algorithm?: string;
  score?: number;
  score_type?: string;
  explanation?: string;
  signals?: {
    cosine_similarity?: number;
    predicted_rating?: number;
    user_mean_rating?: number;
    correlated_book?: string;
    correlated_rating?: number;
    similarity_weight?: number;
    hybrid_score?: number;
    content_score_norm?: number;
    collaborative_score_norm?: number;
    alpha_weight?: number;
    contributing_factors?: string[];
    matched_genres?: string[];
    source_book?: string;
    source_book_id?: number;
  };
  similarity?: number;
  library_status?: 'saved' | 'reading' | 'read';
  library_updated_at?: string;
  user_rating?: number;
  is_liked?: boolean;
  is_disliked?: boolean;
  is_purchased?: boolean;
  description?: string | null;
  description_source?: string;
  summary?: string;
  isbn?: string;
  isbn13?: string;
}

export interface User {
  user_id: string;
  name: string;
  bio: string;
  avatar: string;
  created_at: string;
}

export interface UserProfileSummary {
  user_id: string;
  total_ratings: number;
  avg_rating: number;
  total_saved: number;
  total_read: number;
  total_liked?: number;
  total_disliked?: number;
  positive_signals_count?: number;
  negative_signals_count?: number;
  favorite_genres: string[];
  favorite_authors: string[];
  genre_stats: {
    genre: string;
    count: number;
    avg_rating: number;
  }[];
  has_history: boolean;
}

export interface UserActivityEvent {
  type: 'rating' | 'library' | 'view' | 'like' | 'dislike';
  book_id: number;
  book?: Book | null;
  rating?: number;
  status?: string;
  duration?: number;
  details: string;
  timestamp: string;
}

export interface UserInsights {
  user_id: string;
  profile_summary: UserProfileSummary;
  engine_status: string;
  timestamp: string;
}

export interface EvaluationModel {
  model: string;
  type: string;
  rmse: number;
  description: string;
}

export interface EvaluationData {
  dataset: string;
  total_books: number;
  total_ratings: number;
  sampled_users: number;
  train_ratings_count: number;
  test_ratings_count: number;
  matrix_sparsity_percent: number;
  models: EvaluationModel[];
  ranking_metrics: {
    precision_at_10: number;
    recall_at_10: number;
    catalogue_coverage_percent: number;
    popularity_bias_percent: number;
  };
  evaluation_notes: string;
}

export interface SimulationResult {
  book_rated: Book;
  rating_given: number;
  before_recommendations: Book[];
  after_recommendations: Book[];
  newly_entered_books: Book[];
  dropped_out_books: Book[];
  profile_shift_summary: string;
}

