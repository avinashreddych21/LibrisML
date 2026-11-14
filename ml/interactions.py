"""
ml/interactions.py
------------------
Centralized configuration of behavioural interaction strengths, rating conversions,
and viewing duration thresholds. Governs how user actions translate into preference
signals across all recommendation models.
"""

from typing import Dict

# 1. Rating interpretation relative to user's mean / standard deviation (Section 5.A & 5.G)
# Converts 1-5 star ratings into preference profile deviation values.
RATING_STRENGTHS: Dict[int, float] = {
    5: 2.0,   # Very strong positive signal (high affinity for features/genres)
    4: 1.0,   # Positive signal (moderate affinity)
    3: 0.0,   # Neutral / weak baseline signal (zero deviation)
    2: -1.0,  # Negative signal (mild push away)
    1: -2.0,  # Very strong negative signal (strong push away)
}

# 2. Behavioral actions and their relative influence weights (Section 5.G)
ACTION_STRENGTHS: Dict[str, float] = {
    "like": 1.2,           # Strong positive preference
    "save": 1.0,           # Strong positive intent ("Want to read")
    "purchase": 2.0,       # High intent commitment / conversion
    "read": 0.3,           # Engagement signal (neutral-to-mild positive, sentiment comes from rating)
    "view_engaged": 0.4,   # Active viewing duration (15s+) - weak to moderate positive
    "view_brief": 0.05,    # Brief click (< 5s) - very weak evidence
    "dislike": -1.5,       # Strong negative feedback (push away & filter)
}

# 3. Viewing duration thresholds in seconds (Section 5.F)
VIEW_DURATION_THRESHOLDS = {
    "min_valid": 1.0,       # Sub-second noise is ignored
    "brief": 5.0,          # Under 5s is classified as brief click
    "engaged": 15.0,       # 15s or longer demonstrates reading description/reviews
    "max_capped": 300.0,   # Cap at 5 minutes to prevent background tab runaway
}

def get_rating_weight(rating: float, user_mean: float = 3.5) -> float:
    """
    Computes the mean-centred weight for an explicit rating.
    If exact discrete rating is provided, blends with predefined scale.
    """
    deviation = float(rating - user_mean)
    # Ensure minimum positive weight for ratings >= 4.0 even if user mean is high
    if rating >= 4.5 and deviation <= 0.2:
        return 0.8
    if rating <= 2.0 and deviation >= -0.2:
        return -0.8
    return deviation

def get_viewing_action_and_weight(duration_seconds: float) -> tuple[str, float]:
    """
    Categorizes viewing duration into interaction type and strength.
    """
    sec = max(0.0, min(duration_seconds, VIEW_DURATION_THRESHOLDS["max_capped"]))
    if sec < VIEW_DURATION_THRESHOLDS["min_valid"]:
        return "view_ignored", 0.0
    if sec < VIEW_DURATION_THRESHOLDS["brief"]:
        return "view_brief", ACTION_STRENGTHS["view_brief"]
    if sec < VIEW_DURATION_THRESHOLDS["engaged"]:
        return "view_moderate", 0.2
    return "view_engaged", ACTION_STRENGTHS["view_engaged"]
