"""
Unit tests for MCDA scoring system.
"""

import pytest
from tech_referee.scoring import WeightedSumCalculator, RecommendationEngine, ScoreBreakdown, ComparisonResults
from tech_referee.models import Constraint, Rating


class TestWeightedSumCalculator:
    """Test cases for WeightedSumCalculator class."""
    
    def test_init(self):
        """Test calculator initialization."""
        calculator = WeightedSumCalculator()
        assert calculator.constraints == []
        assert calculator.ratings == []
        assert calculator.normalized_weights == {}
    
    def test_set_constraints_valid(self):
        """Test setting valid constraints."""
        constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Budget", weight=6),
            Constraint(name="Learning Curve", weight=4)
        ]
        
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        
        assert len(calculator.constraints) == 3
        assert calculator.constraints[0].name == "Performance"
        
        # Check normalized weights sum to 1.0
        total_normalized = sum(calculator.normalized_weights.values())
        assert abs(total_normalized - 1.0) < 0.0001
        
        # Check specific normalized weights
        expected_performance = 8 / 18  # 8 out of total 18
        assert abs(calculator.normalized_weights["Performance"] - expected_performance) < 0.0001
    
    def test_set_constraints_empty(self):
        """Test that empty constraints list is rejected."""
        calculator = WeightedSumCalculator()
        
        with pytest.raises(ValueError, match="Constraints list cannot be empty"):
            calculator.set_constraints([])
    
    def test_set_constraints_zero_weights(self):
        """Test that constraints with zero total weight are handled."""
        # Since Constraint model validates weights 1-10, we can't test zero weights directly
        # This test verifies the calculator handles edge cases properly
        constraints = [
            Constraint(name="Test", weight=1)  # Minimum valid weight
        ]
        
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        
        # Should work fine with minimum weight
        assert calculator.normalized_weights["Test"] == 1.0
    
    def test_set_ratings_valid(self):
        """Test setting valid ratings."""
        ratings = [
            Rating(constraint_name="Performance", tech_option="React", rating=8),
            Rating(constraint_name="Performance", tech_option="Vue", rating=7),
            Rating(constraint_name="Budget", tech_option="React", rating=6),
            Rating(constraint_name="Budget", tech_option="Vue", rating=8)
        ]
        
        calculator = WeightedSumCalculator()
        calculator.set_ratings(ratings)
        
        assert len(calculator.ratings) == 4
        assert calculator.ratings[0].tech_option == "React"
    
    def test_set_ratings_empty(self):
        """Test that empty ratings list is rejected."""
        calculator = WeightedSumCalculator()
        
        with pytest.raises(ValueError, match="Ratings list cannot be empty"):
            calculator.set_ratings([])
    
    def test_calculate_weighted_scores_complete(self):
        """Test complete weighted score calculation."""
        # Set up constraints
        constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Budget", weight=2)
        ]
        
        # Set up ratings
        ratings = [
            Rating(constraint_name="Performance", tech_option="React", rating=8),
            Rating(constraint_name="Performance", tech_option="Vue", rating=6),
            Rating(constraint_name="Budget", tech_option="React", rating=4),
            Rating(constraint_name="Budget", tech_option="Vue", rating=9)
        ]
        
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        
        results = calculator.calculate_weighted_scores()
        
        # Check that we have results for both technologies
        assert "React" in results
        assert "Vue" in results
        
        # Check React scores
        react_breakdown = results["React"]
        assert react_breakdown.tech_option == "React"
        assert react_breakdown.raw_ratings["Performance"] == 8
        assert react_breakdown.raw_ratings["Budget"] == 4
        
        # Check weighted scores (Performance weight: 0.8, Budget weight: 0.2)
        expected_react_performance = 8 * 0.8  # 6.4
        expected_react_budget = 4 * 0.2       # 0.8
        expected_react_total = 6.4 + 0.8      # 7.2
        
        assert abs(react_breakdown.constraint_scores["Performance"] - expected_react_performance) < 0.0001
        assert abs(react_breakdown.constraint_scores["Budget"] - expected_react_budget) < 0.0001
        assert abs(react_breakdown.total_score - expected_react_total) < 0.0001
        
        # Check Vue scores
        vue_breakdown = results["Vue"]
        expected_vue_performance = 6 * 0.8  # 4.8
        expected_vue_budget = 9 * 0.2       # 1.8
        expected_vue_total = 4.8 + 1.8      # 6.6
        
        assert abs(vue_breakdown.total_score - expected_vue_total) < 0.0001
    
    def test_calculate_weighted_scores_no_setup(self):
        """Test that calculation fails without proper setup."""
        calculator = WeightedSumCalculator()
        
        with pytest.raises(ValueError, match="Must set constraints and ratings"):
            calculator.calculate_weighted_scores()


class TestRecommendationEngine:
    """Test cases for RecommendationEngine class."""
    
    def test_init(self):
        """Test recommendation engine initialization."""
        engine = RecommendationEngine()
        assert engine.marginal_threshold == 0.05
    
    def test_generate_recommendation_clear_winner(self):
        """Test recommendation generation with clear winner."""
        # Create score breakdowns with clear winner
        score_breakdowns = {
            "React": ScoreBreakdown(
                tech_option="React",
                total_score=8.0,
                constraint_scores={"Performance": 6.4, "Budget": 1.6},
                raw_ratings={"Performance": 8, "Budget": 8}
            ),
            "Vue": ScoreBreakdown(
                tech_option="Vue",
                total_score=6.0,
                constraint_scores={"Performance": 4.8, "Budget": 1.2},
                raw_ratings={"Performance": 6, "Budget": 6}
            )
        }
        
        constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Budget", weight=2)
        ]
        
        engine = RecommendationEngine()
        result = engine.generate_recommendation(score_breakdowns, constraints)
        
        assert result.winner == "React"
        assert result.score_difference == 2.0
        assert not result.is_marginal
        assert result.confidence_level == "high"
        assert "React" in result.reasoning
        assert "recommended choice" in result.reasoning
        
        # Check strengths
        assert "React" in result.strengths
        assert "Vue" in result.strengths
    
    def test_generate_recommendation_marginal_decision(self):
        """Test recommendation generation with marginal decision."""
        # Create score breakdowns with marginal difference
        score_breakdowns = {
            "React": ScoreBreakdown(
                tech_option="React",
                total_score=7.0,
                constraint_scores={"Performance": 5.6, "Budget": 1.4},
                raw_ratings={"Performance": 7, "Budget": 7}
            ),
            "Vue": ScoreBreakdown(
                tech_option="Vue",
                total_score=6.8,
                constraint_scores={"Performance": 5.44, "Budget": 1.36},
                raw_ratings={"Performance": 6.8, "Budget": 6.8}
            )
        }
        
        constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Budget", weight=2)
        ]
        
        engine = RecommendationEngine()
        result = engine.generate_recommendation(score_breakdowns, constraints)
        
        assert result.winner == "React"
        assert result.is_marginal
        assert result.confidence_level == "low"
        assert "close decision" in result.reasoning
        assert "marginal" in result.reasoning
    
    def test_generate_recommendation_wrong_count(self):
        """Test that wrong number of technologies is rejected."""
        score_breakdowns = {
            "React": ScoreBreakdown("React", 7.0, {}, {})
        }
        
        constraints = [Constraint(name="Performance", weight=8)]
        
        engine = RecommendationEngine()
        
        with pytest.raises(ValueError, match="Must have exactly 2 technology options"):
            engine.generate_recommendation(score_breakdowns, constraints)
    
    def test_is_marginal_decision_true(self):
        """Test marginal decision detection - true case."""
        engine = RecommendationEngine()
        
        # 3% difference should be marginal
        assert engine._is_marginal_decision(10.0, 9.7)
        
        # Exactly 5% should be marginal
        assert engine._is_marginal_decision(10.0, 9.5)
    
    def test_is_marginal_decision_false(self):
        """Test marginal decision detection - false case."""
        engine = RecommendationEngine()
        
        # 10% difference should not be marginal
        assert not engine._is_marginal_decision(10.0, 9.0)
        
        # 6% difference should not be marginal
        assert not engine._is_marginal_decision(10.0, 9.4)
    
    def test_assess_confidence_levels(self):
        """Test confidence level assessment."""
        engine = RecommendationEngine()
        
        # High confidence: >15% difference
        assert engine._assess_confidence(2.0, 10.0) == "high"
        
        # Medium confidence: 5-15% difference
        assert engine._assess_confidence(1.0, 10.0) == "medium"
        
        # Low confidence: ≤5% difference
        assert engine._assess_confidence(0.3, 10.0) == "low"
        
        # Edge case: zero winner score
        assert engine._assess_confidence(1.0, 0.0) == "low"
    
    def test_identify_strengths(self):
        """Test strength identification."""
        score_breakdowns = {
            "React": ScoreBreakdown(
                tech_option="React",
                total_score=7.0,
                constraint_scores={"Performance": 4.0, "Budget": 2.0, "Learning": 1.0},
                raw_ratings={"Performance": 8, "Budget": 7, "Learning": 4}
            ),
            "Vue": ScoreBreakdown(
                tech_option="Vue",
                total_score=6.0,
                constraint_scores={"Performance": 2.0, "Budget": 3.0, "Learning": 1.0},
                raw_ratings={"Performance": 5, "Budget": 9, "Learning": 6}
            )
        }
        
        constraints = [
            Constraint(name="Performance", weight=5),
            Constraint(name="Budget", weight=3),
            Constraint(name="Learning", weight=2)
        ]
        
        engine = RecommendationEngine()
        strengths = engine._identify_strengths(score_breakdowns, constraints)
        
        # React should have Performance and Budget as strengths (raw ratings ≥6)
        assert "Performance" in strengths["React"]
        assert "Budget" in strengths["React"]
        assert "Learning" not in strengths["React"]  # Raw rating too low (4)
        
        # Vue should have Budget and Learning as strengths
        assert "Budget" in strengths["Vue"]
        assert "Learning" in strengths["Vue"]
        assert "Performance" not in strengths["Vue"]  # Raw rating too low (5)