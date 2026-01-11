"""
MCDA scoring system for The Referee technology comparison tool.

This module implements the Multi-Criteria Decision Analysis (MCDA) scoring system
using the Weighted Sum Model (WSM) approach. It calculates weighted scores for
technology options and generates recommendations with reasoning.
"""

from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from tech_referee.models import Constraint, Rating


@dataclass
class ScoreBreakdown:
    """
    Detailed breakdown of scores for a technology option.
    
    Attributes:
        tech_option: Name of the technology option
        total_score: Final weighted sum score
        constraint_scores: Dict mapping constraint names to weighted scores
        raw_ratings: Dict mapping constraint names to raw ratings (1-10)
    """
    tech_option: str
    total_score: float
    constraint_scores: Dict[str, float]
    raw_ratings: Dict[str, int]


@dataclass
class ComparisonResults:
    """
    Complete results of a technology comparison.
    
    Attributes:
        tech_options: Tuple of the two technology options compared
        score_breakdowns: List of ScoreBreakdown objects for each technology
        winner: Name of the winning technology option
        score_difference: Absolute difference between the two scores
        is_marginal: Whether the decision is marginal (≤5% difference)
        confidence_level: Confidence level ('high', 'medium', 'low')
        reasoning: Textual explanation of the recommendation
        strengths: Dict mapping tech options to their top-performing constraints
    """
    tech_options: Tuple[str, str]
    score_breakdowns: List[ScoreBreakdown]
    winner: str
    score_difference: float
    is_marginal: bool
    confidence_level: str
    reasoning: str
    strengths: Dict[str, List[str]]


class WeightedSumCalculator:
    """
    Implements the Weighted Sum Model (WSM) for MCDA calculations.
    
    The WSM calculates scores using the formula:
    Score = Σ(weight_i × rating_i) for each technology option
    
    Weights are normalized to sum to 1.0 for consistent scoring.
    """
    
    def __init__(self):
        """Initialize the calculator."""
        self.constraints: List[Constraint] = []
        self.ratings: List[Rating] = []
        self.normalized_weights: Dict[str, float] = {}
    
    def set_constraints(self, constraints: List[Constraint]) -> None:
        """
        Set the constraints and calculate normalized weights.
        
        Args:
            constraints: List of Constraint objects with weights
            
        Raises:
            ValueError: If constraints list is empty or weights sum to zero
        """
        if not constraints:
            raise ValueError("Constraints list cannot be empty")
        
        self.constraints = constraints
        self.normalized_weights = self._normalize_weights(constraints)
        
        # Update constraint objects with normalized weights
        for constraint in self.constraints:
            constraint.normalized_weight = self.normalized_weights[constraint.name]
    
    def set_ratings(self, ratings: List[Rating]) -> None:
        """
        Set the ratings for calculation.
        
        Args:
            ratings: List of Rating objects
            
        Raises:
            ValueError: If ratings list is empty
        """
        if not ratings:
            raise ValueError("Ratings list cannot be empty")
        
        self.ratings = ratings
    
    def calculate_weighted_scores(self) -> Dict[str, ScoreBreakdown]:
        """
        Calculate weighted scores for all technology options.
        
        Returns:
            Dictionary mapping technology option names to ScoreBreakdown objects
            
        Raises:
            ValueError: If constraints or ratings are not set
        """
        if not self.constraints or not self.ratings:
            raise ValueError("Must set constraints and ratings before calculating scores")
        
        # Group ratings by technology option
        ratings_by_tech = self._group_ratings_by_tech()
        
        # Calculate scores for each technology option
        score_breakdowns = {}
        
        for tech_option, tech_ratings in ratings_by_tech.items():
            breakdown = self._calculate_tech_score(tech_option, tech_ratings)
            score_breakdowns[tech_option] = breakdown
        
        return score_breakdowns
    
    def _normalize_weights(self, constraints: List[Constraint]) -> Dict[str, float]:
        """
        Normalize constraint weights to sum to 1.0.
        
        Args:
            constraints: List of Constraint objects
            
        Returns:
            Dictionary mapping constraint names to normalized weights
            
        Raises:
            ValueError: If total weight is zero or negative
        """
        total_weight = sum(constraint.weight for constraint in constraints)
        
        if total_weight <= 0:
            raise ValueError("Total weight must be positive")
        
        normalized = {}
        for constraint in constraints:
            normalized[constraint.name] = constraint.weight / total_weight
        
        return normalized
    
    def _group_ratings_by_tech(self) -> Dict[str, List[Rating]]:
        """
        Group ratings by technology option.
        
        Returns:
            Dictionary mapping technology option names to lists of ratings
        """
        grouped = {}
        
        for rating in self.ratings:
            if rating.tech_option not in grouped:
                grouped[rating.tech_option] = []
            grouped[rating.tech_option].append(rating)
        
        return grouped
    
    def _calculate_tech_score(self, tech_option: str, tech_ratings: List[Rating]) -> ScoreBreakdown:
        """
        Calculate the weighted score for a single technology option.
        
        Args:
            tech_option: Name of the technology option
            tech_ratings: List of ratings for this technology
            
        Returns:
            ScoreBreakdown object with detailed scoring information
        """
        constraint_scores = {}
        raw_ratings = {}
        total_score = 0.0
        
        for rating in tech_ratings:
            constraint_name = rating.constraint_name
            
            # Get normalized weight for this constraint
            normalized_weight = self.normalized_weights.get(constraint_name, 0.0)
            
            # Calculate weighted score for this constraint
            weighted_score = rating.rating * normalized_weight
            
            # Store the weighted score in the rating object
            rating.weighted_score = weighted_score
            
            # Accumulate results
            constraint_scores[constraint_name] = weighted_score
            raw_ratings[constraint_name] = rating.rating
            total_score += weighted_score
        
        return ScoreBreakdown(
            tech_option=tech_option,
            total_score=total_score,
            constraint_scores=constraint_scores,
            raw_ratings=raw_ratings
        )


class RecommendationEngine:
    """
    Generates recommendations and reasoning based on MCDA scoring results.
    
    The engine analyzes score differences, identifies marginal decisions,
    and provides reasoning based on constraint performance.
    """
    
    def __init__(self):
        """Initialize the recommendation engine."""
        self.marginal_threshold = 0.05  # 5% threshold for marginal decisions
    
    def generate_recommendation(
        self, 
        score_breakdowns: Dict[str, ScoreBreakdown],
        constraints: List[Constraint]
    ) -> ComparisonResults:
        """
        Generate a complete recommendation based on scoring results.
        
        Args:
            score_breakdowns: Dictionary of ScoreBreakdown objects by tech option
            constraints: List of Constraint objects used in scoring
            
        Returns:
            ComparisonResults object with complete recommendation
            
        Raises:
            ValueError: If not exactly 2 technology options provided
        """
        if len(score_breakdowns) != 2:
            raise ValueError("Must have exactly 2 technology options for comparison")
        
        # Get the two technology options and their scores
        tech_options = list(score_breakdowns.keys())
        scores = [score_breakdowns[tech].total_score for tech in tech_options]
        
        # Identify winner and calculate score difference
        winner_idx = 0 if scores[0] > scores[1] else 1
        winner = tech_options[winner_idx]
        loser = tech_options[1 - winner_idx]
        
        winner_score = scores[winner_idx]
        loser_score = scores[1 - winner_idx]
        score_difference = abs(winner_score - loser_score)
        
        # Determine if decision is marginal
        is_marginal = self._is_marginal_decision(winner_score, loser_score)
        
        # Assess confidence level
        confidence_level = self._assess_confidence(score_difference, winner_score)
        
        # Generate reasoning
        reasoning = self._generate_reasoning(
            winner, loser, winner_score, loser_score, 
            is_marginal, score_breakdowns, constraints
        )
        
        # Identify strengths for each technology
        strengths = self._identify_strengths(score_breakdowns, constraints)
        
        return ComparisonResults(
            tech_options=(tech_options[0], tech_options[1]),
            score_breakdowns=list(score_breakdowns.values()),
            winner=winner,
            score_difference=score_difference,
            is_marginal=is_marginal,
            confidence_level=confidence_level,
            reasoning=reasoning,
            strengths=strengths
        )
    
    def _is_marginal_decision(self, winner_score: float, loser_score: float) -> bool:
        """
        Determine if the decision is marginal (≤5% difference).
        
        Args:
            winner_score: Score of the winning technology
            loser_score: Score of the losing technology
            
        Returns:
            True if the decision is marginal, False otherwise
        """
        if winner_score == 0:
            return loser_score == 0
        
        percentage_difference = abs(winner_score - loser_score) / winner_score
        return percentage_difference <= self.marginal_threshold
    
    def _assess_confidence(self, score_difference: float, winner_score: float) -> str:
        """
        Assess confidence level based on score difference.
        
        Args:
            score_difference: Absolute difference between scores
            winner_score: Score of the winning technology
            
        Returns:
            Confidence level: 'high', 'medium', or 'low'
        """
        if winner_score == 0:
            return 'low'
        
        percentage_difference = score_difference / winner_score
        
        if percentage_difference > 0.15:  # >15% difference
            return 'high'
        elif percentage_difference > 0.05:  # 5-15% difference
            return 'medium'
        else:  # ≤5% difference
            return 'low'
    
    def _generate_reasoning(
        self,
        winner: str,
        loser: str,
        winner_score: float,
        loser_score: float,
        is_marginal: bool,
        score_breakdowns: Dict[str, ScoreBreakdown],
        constraints: List[Constraint]
    ) -> str:
        """
        Generate textual reasoning for the recommendation.
        
        Args:
            winner: Name of winning technology
            loser: Name of losing technology
            winner_score: Winner's total score
            loser_score: Loser's total score
            is_marginal: Whether decision is marginal
            score_breakdowns: Score breakdown data
            constraints: List of constraints
            
        Returns:
            Formatted reasoning text
        """
        reasoning_parts = []
        
        # Main recommendation
        if is_marginal:
            reasoning_parts.append(
                f"This is a close decision between {winner} and {loser}. "
                f"While {winner} has a slight edge (score: {winner_score:.2f} vs {loser_score:.2f}), "
                f"the difference is marginal (≤5%). Consider your specific context and priorities."
            )
        else:
            percentage_diff = ((winner_score - loser_score) / winner_score) * 100
            reasoning_parts.append(
                f"{winner} is the recommended choice with a score of {winner_score:.2f} "
                f"compared to {loser}'s {loser_score:.2f} ({percentage_diff:.1f}% advantage)."
            )
        
        # Add constraint-specific insights
        winner_breakdown = score_breakdowns[winner]
        loser_breakdown = score_breakdowns[loser]
        
        # Find where winner excels
        winner_advantages = []
        for constraint_name, winner_weighted_score in winner_breakdown.constraint_scores.items():
            loser_weighted_score = loser_breakdown.constraint_scores.get(constraint_name, 0)
            if winner_weighted_score > loser_weighted_score:
                # Find the constraint object to get weight info
                constraint = next((c for c in constraints if c.name == constraint_name), None)
                if constraint and constraint.weight >= 7:  # High importance constraints
                    winner_advantages.append(constraint_name)
        
        if winner_advantages:
            reasoning_parts.append(
                f"{winner} particularly excels in: {', '.join(winner_advantages[:3])}."
            )
        
        return " ".join(reasoning_parts)
    
    def _identify_strengths(
        self, 
        score_breakdowns: Dict[str, ScoreBreakdown],
        constraints: List[Constraint]
    ) -> Dict[str, List[str]]:
        """
        Identify top-performing constraints for each technology option.
        
        Args:
            score_breakdowns: Score breakdown data
            constraints: List of constraints
            
        Returns:
            Dictionary mapping tech options to lists of their strength areas
        """
        strengths = {}
        
        for tech_option, breakdown in score_breakdowns.items():
            # Sort constraints by weighted score for this technology
            sorted_constraints = sorted(
                breakdown.constraint_scores.items(),
                key=lambda x: x[1],  # Sort by weighted score
                reverse=True
            )
            
            # Take top 2-3 constraints as strengths
            tech_strengths = []
            for constraint_name, weighted_score in sorted_constraints[:3]:
                # Only include if the raw rating is reasonably good (≥6)
                raw_rating = breakdown.raw_ratings.get(constraint_name, 0)
                if raw_rating >= 6:
                    tech_strengths.append(constraint_name)
            
            strengths[tech_option] = tech_strengths
        
        return strengths