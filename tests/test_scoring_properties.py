"""
Property-based tests for MCDA scoring system.

These tests use Hypothesis to verify properties hold across many generated inputs.
"""

import pytest
from hypothesis import given, strategies as st
from tech_referee.scoring import WeightedSumCalculator, RecommendationEngine
from tech_referee.models import Constraint, Rating


class TestScoringProperties:
    """Property-based tests for scoring system."""
    
    @given(
        st.lists(
            st.tuples(
                st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # constraint name
                st.integers(min_value=1, max_value=10)  # weight
            ),
            min_size=1,
            max_size=5,
            unique_by=lambda x: x[0]  # Ensure unique constraint names
        ),
        st.lists(
            st.tuples(
                st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # tech option
                st.integers(min_value=1, max_value=10)  # rating
            ),
            min_size=2,
            max_size=4,
            unique_by=lambda x: x[0]  # Ensure unique tech options
        )
    )
    def test_weighted_score_calculation_property(self, constraint_data, tech_data):
        """
        Feature: tech-referee, Property 5: Weighted Score Calculation
        
        Property: For any set of constraints with weights and ratings, the calculated
        weighted scores should equal the sum of (rating × normalized_weight) for each constraint.
        
        **Validates: Requirements 3.3, 3.4**
        """
        # Create constraints
        constraints = [
            Constraint(name=name.strip(), weight=weight)
            for name, weight in constraint_data
        ]
        
        # Create ratings for each constraint-tech combination
        ratings = []
        for constraint_name, _ in constraint_data:
            constraint_name_clean = constraint_name.strip()
            for tech_name, rating in tech_data:
                ratings.append(Rating(
                    constraint_name=constraint_name_clean,
                    tech_option=tech_name.strip(),
                    rating=rating
                ))
        
        # Calculate scores
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        
        results = calculator.calculate_weighted_scores()
        
        # Verify the weighted score calculation property
        for tech_name, _ in tech_data:
            tech_name_clean = tech_name.strip()
            if tech_name_clean in results:
                breakdown = results[tech_name_clean]
                
                # Calculate expected total score manually
                expected_total = 0.0
                for constraint_name, _ in constraint_data:
                    constraint_name_clean = constraint_name.strip()
                    normalized_weight = calculator.normalized_weights[constraint_name_clean]
                    raw_rating = breakdown.raw_ratings[constraint_name_clean]
                    expected_weighted = raw_rating * normalized_weight
                    expected_total += expected_weighted
                    
                    # Verify individual constraint score
                    actual_weighted = breakdown.constraint_scores[constraint_name_clean]
                    assert abs(actual_weighted - expected_weighted) < 0.0001
                
                # Verify total score
                assert abs(breakdown.total_score - expected_total) < 0.0001
                
                # Verify score is within reasonable bounds (with floating point tolerance)
                assert 0 <= breakdown.total_score <= 10.0001
    
    @given(
        st.lists(
            st.integers(min_value=1, max_value=10),
            min_size=1,
            max_size=5
        )
    )
    def test_weight_normalization_property(self, weights):
        """
        Feature: tech-referee, Property 5: Weighted Score Calculation
        
        Property: For any set of positive weights, the normalized weights
        should sum to exactly 1.0.
        
        **Validates: Requirements 3.3, 3.4**
        """
        # Create constraints with the given weights
        constraints = [
            Constraint(name=f"Constraint_{i}", weight=weight)
            for i, weight in enumerate(weights)
        ]
        
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        
        # Verify normalization property
        total_normalized = sum(calculator.normalized_weights.values())
        assert abs(total_normalized - 1.0) < 0.0001
        
        # Verify each normalized weight is positive and ≤ 1
        for normalized_weight in calculator.normalized_weights.values():
            assert 0 < normalized_weight <= 1.0
    
    @given(
        st.tuples(
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # tech1
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip())   # tech2
        ).filter(lambda x: x[0].strip() != x[1].strip()),  # Ensure different
        st.lists(
            st.tuples(
                st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # constraint name
                st.integers(min_value=1, max_value=10),  # weight
                st.integers(min_value=1, max_value=10),  # rating1
                st.integers(min_value=1, max_value=10)   # rating2
            ),
            min_size=1,
            max_size=3,
            unique_by=lambda x: x[0]  # Ensure unique constraint names
        )
    )
    def test_winner_identification_property(self, tech_options, constraint_ratings):
        """
        Feature: tech-referee, Property 7: Winner Identification
        
        Property: For any two technology options with different total scores,
        the recommendation engine should correctly identify the higher-scoring option as the winner.
        
        **Validates: Requirements 5.1**
        """
        tech1, tech2 = tech_options[0].strip(), tech_options[1].strip()
        
        # Create constraints and ratings
        constraints = []
        ratings = []
        
        for constraint_name, weight, rating1, rating2 in constraint_ratings:
            constraint_name = constraint_name.strip()
            constraints.append(Constraint(name=constraint_name, weight=weight))
            ratings.append(Rating(constraint_name=constraint_name, tech_option=tech1, rating=rating1))
            ratings.append(Rating(constraint_name=constraint_name, tech_option=tech2, rating=rating2))
        
        # Calculate scores
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        
        score_breakdowns = calculator.calculate_weighted_scores()
        
        # Generate recommendation
        engine = RecommendationEngine()
        result = engine.generate_recommendation(score_breakdowns, constraints)
        
        # Verify winner identification property
        tech1_score = score_breakdowns[tech1].total_score
        tech2_score = score_breakdowns[tech2].total_score
        
        if tech1_score > tech2_score:
            assert result.winner == tech1
        elif tech2_score > tech1_score:
            assert result.winner == tech2
        else:
            # In case of tie, either could be winner (implementation dependent)
            assert result.winner in [tech1, tech2]
        
        # Verify score difference is calculated correctly
        expected_difference = abs(tech1_score - tech2_score)
        assert abs(result.score_difference - expected_difference) < 0.0001
    
    @given(
        st.tuples(
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # tech1
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip())   # tech2
        ).filter(lambda x: x[0].strip() != x[1].strip()),  # Ensure different
        st.integers(min_value=1, max_value=10),  # base_rating
        st.integers(min_value=1, max_value=10)   # weight
    )
    def test_marginal_decision_detection_property(self, tech_options, base_rating, weight):
        """
        Feature: tech-referee, Property 8: Marginal Decision Detection
        
        Property: For any two technology options where the score difference is within 5%
        of the higher score, the system should flag the decision as marginal.
        
        **Validates: Requirements 5.3**
        """
        tech1, tech2 = tech_options[0].strip(), tech_options[1].strip()
        
        # Create a scenario where we can control the score difference
        # Use same rating for both techs to create a tie (0% difference)
        constraints = [Constraint(name="Test Constraint", weight=weight)]
        ratings = [
            Rating(constraint_name="Test Constraint", tech_option=tech1, rating=base_rating),
            Rating(constraint_name="Test Constraint", tech_option=tech2, rating=base_rating)
        ]
        
        # Calculate scores
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        
        score_breakdowns = calculator.calculate_weighted_scores()
        
        # Generate recommendation
        engine = RecommendationEngine()
        result = engine.generate_recommendation(score_breakdowns, constraints)
        
        # With identical ratings, the difference should be 0% (marginal)
        assert result.is_marginal
        assert result.confidence_level == "low"
    
    @given(
        st.lists(
            st.tuples(
                st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # constraint name
                st.integers(min_value=1, max_value=10),  # weight
                st.integers(min_value=6, max_value=10)   # good rating (≥6 for strength)
            ),
            min_size=1,
            max_size=3,
            unique_by=lambda x: x[0]  # Ensure unique constraint names
        ),
        st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip())  # tech option
    )
    def test_strength_analysis_property(self, constraint_data, tech_option):
        """
        Feature: tech-referee, Property 9: Strength Analysis
        
        Property: For any completed evaluation, the system should correctly identify
        the top-performing constraints for each technology option based on weighted scores.
        
        **Validates: Requirements 5.4**
        """
        tech_option = tech_option.strip()
        
        # Create constraints and ratings
        constraints = []
        ratings = []
        
        for constraint_name, weight, rating in constraint_data:
            constraint_name = constraint_name.strip()
            constraints.append(Constraint(name=constraint_name, weight=weight))
            ratings.append(Rating(constraint_name=constraint_name, tech_option=tech_option, rating=rating))
        
        # Add a second tech option with lower ratings to ensure comparison works
        other_tech = "Other_Tech"
        for constraint_name, weight, rating in constraint_data:
            constraint_name = constraint_name.strip()
            # Give other tech lower ratings
            lower_rating = max(1, rating - 2)
            ratings.append(Rating(constraint_name=constraint_name, tech_option=other_tech, rating=lower_rating))
        
        # Calculate scores
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        
        score_breakdowns = calculator.calculate_weighted_scores()
        
        # Generate recommendation
        engine = RecommendationEngine()
        result = engine.generate_recommendation(score_breakdowns, constraints)
        
        # Verify strength analysis property
        tech_strengths = result.strengths.get(tech_option, [])
        
        # All identified strengths should be actual constraint names
        constraint_names = [c.name for c in constraints]
        for strength in tech_strengths:
            assert strength in constraint_names
        
        # Strengths should be based on good performance (rating ≥6)
        tech_breakdown = score_breakdowns[tech_option]
        for strength in tech_strengths:
            raw_rating = tech_breakdown.raw_ratings[strength]
            assert raw_rating >= 6
    
    @given(
        st.lists(
            st.integers(min_value=1, max_value=10),
            min_size=2,
            max_size=5
        ),
        st.lists(
            st.integers(min_value=1, max_value=10),
            min_size=2,
            max_size=5
        )
    )
    def test_score_monotonicity_property(self, weights, ratings):
        """
        Feature: tech-referee, Property 5: Weighted Score Calculation
        
        Property: For any technology option, if all ratings increase while weights
        stay the same, the total weighted score should also increase.
        
        **Validates: Requirements 3.3, 3.4**
        """
        # Ensure we have the same number of constraints and ratings
        min_length = min(len(weights), len(ratings))
        weights = weights[:min_length]
        ratings = ratings[:min_length]
        
        # Create constraints
        constraints = [
            Constraint(name=f"Constraint_{i}", weight=weight)
            for i, weight in enumerate(weights)
        ]
        
        # Create ratings for original scenario
        original_ratings = [
            Rating(constraint_name=f"Constraint_{i}", tech_option="TestTech", rating=rating)
            for i, rating in enumerate(ratings)
        ]
        
        # Create ratings for improved scenario (all ratings +1, capped at 10)
        improved_ratings = [
            Rating(constraint_name=f"Constraint_{i}", tech_option="TestTech", rating=min(10, rating + 1))
            for i, rating in enumerate(ratings)
        ]
        
        # Calculate original score
        calculator1 = WeightedSumCalculator()
        calculator1.set_constraints(constraints)
        calculator1.set_ratings(original_ratings)
        original_results = calculator1.calculate_weighted_scores()
        original_score = original_results["TestTech"].total_score
        
        # Calculate improved score
        calculator2 = WeightedSumCalculator()
        calculator2.set_constraints(constraints)
        calculator2.set_ratings(improved_ratings)
        improved_results = calculator2.calculate_weighted_scores()
        improved_score = improved_results["TestTech"].total_score
        
        # Verify monotonicity property: improved ratings should lead to higher or equal score
        assert improved_score >= original_score
        
        # If any rating actually improved (wasn't already at max), score should be strictly higher
        any_improved = any(
            min(10, orig + 1) > orig 
            for orig in ratings
        )
        if any_improved:
            assert improved_score > original_score