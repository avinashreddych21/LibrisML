"""
tests/test_preprocessing.py
---------------------------
Tests for data loading, index mapping, and preprocessing.
"""

import os
import numpy as np
import pandas as pd
from ml.data_preprocessing import DataLoader, Preprocessor

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def test_data_loader_processed_books():
    loader = DataLoader(DATA_DIR)
    books = loader.load_processed_books()
    assert isinstance(books, list)
    assert len(books) > 0
    sample = books[0]
    assert "book_id" in sample
    assert "title" in sample
    assert "authors" in sample
    assert "weighted_rating" in sample
    assert "genres" in sample


def test_data_loader_tfidf_matrix():
    loader = DataLoader(DATA_DIR)
    mat = loader.load_tfidf_matrix()
    assert mat.shape[0] == 10000
    assert mat.shape[1] > 0
    assert not np.isnan(mat.data).any()


def test_book_id_mappings():
    loader = DataLoader(DATA_DIR)
    books = loader.load_processed_books()
    book_id_to_idx, idx_to_book_id = Preprocessor.build_book_id_mappings(books)

    assert len(book_id_to_idx) == len(books)
    assert len(idx_to_book_id) == len(books)

    # Test roundtrip mapping for sample books
    for b in books[:20]:
        bid = b["book_id"]
        idx = book_id_to_idx[bid]
        assert idx_to_book_id[idx] == bid


def test_bayesian_weighted_rating_calculation():
    # Construct small test dataset
    raw_books = pd.DataFrame({
        "book_id": [1, 2, 3],
        "goodreads_book_id": [101, 102, 103],
        "title": ["Book A", "Book B", "Book C"],
        "authors": ["Author 1", "Author 2", "Author 3"],
        "original_publication_year": [2010, 2015, 2020],
        "average_rating": [4.8, 3.2, 4.0],
        "ratings_count": [10000, 50, 5000]
    })
    tags = pd.DataFrame({"tag_id": [1], "tag_name": ["fantasy"]})
    book_tags = pd.DataFrame({"goodreads_book_id": [101], "tag_id": [1], "count": [10]})

    preprocessor = Preprocessor(DATA_DIR)
    processed = preprocessor.process_books_metadata(raw_books, tags, book_tags)

    assert "weighted_rating" in processed.columns
    assert "primary_genre" in processed.columns
    # High votes with high rating should have higher weighted rating than low votes with same rating
    assert processed.loc[0, "weighted_rating"] > processed.loc[1, "weighted_rating"]


def test_unrated_distinguished_from_zero():
    # In collaborative filtering, unrated items are not rating 0 (worst rating),
    # but rather neutral / missing (centered rating 0 = mean rating)
    ratings_data = pd.DataFrame({
        "user_id": [1, 1, 2],
        "book_id": [10, 20, 10],
        "rating": [5.0, 3.0, 4.0]
    })
    user_map = {1: 0, 2: 1}
    book_map = {10: 0, 20: 1}

    R_centered, R_normed, user_means, global_mean = Preprocessor.build_centered_sparse_matrix(
        ratings_data, user_map, book_map, n_users=2, n_books=2
    )

    # User 1 mean = 4.0. For book 10: 5.0 - 4.0 = +1.0. For book 20: 3.0 - 4.0 = -1.0
    assert user_means[1] == 4.0
    assert R_centered[0, 0] == 1.0
    assert R_centered[0, 1] == -1.0
    # User 2 has not rated book 20: in sparse matrix it is 0.0 (neutral, no deviation)
    assert R_centered[1, 1] == 0.0
