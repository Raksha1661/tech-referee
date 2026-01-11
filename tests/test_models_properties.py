"""
Property-based tests for core data models.

These tests use Hypothesis to verify properties hold across many generated inputs.
"""

import pytest
from hypothesis import given, strategies as st
from tech_referee.models import Constraint, Rating


class TestConstraintProperties:
    """Property-based tests for Constraint validation."""
    
    @given(st.integers(min_value=1, max_value=10))
    def test_constraint_weight_validation_property(self, weight):
        """
        Feature: tech-referee, Property 2: Constraint Weight Validation
        
        Property: For any constraint entry, when a user provides a weight,
        the system should only accept values within the 1-10 range and reject all others.
        
        **Validates: Requirements 2.2**
        """
        # Valid weights (1-10) should be accepted
        constraint = Constraint(name="Test Constraint", weight=weight)
        assert constraint.weight == weight
        assert 1 <= constraint.weight <= 10
    
    @given(st.integers().filter(lambda x: x < 1 or x > 10))
    def test_constraint_weight_validation_invalid_property(self, invalid_weight):
        """
        Feature: tech-referee, Property 2: Constraint Weight Validation
        
        Property: For any constraint entry with invalid weight,
        the system should reject it with appropriate error.
        
        **Validates: Requirements 2.2**
        """
        # Invalid weights (outside 1-10) should be rejected
        with pytest.raises(ValueError, match="Weight must be between 1 and 10"):
            Constraint(name="Test Constraint", weight=invalid_weight)
    
    @given(st.text().filter(lambda x: not x.strip()))
    def test_constraint_name_validation_empty_property(self, empty_name):
        """
        Feature: tech-referee, Property 2: Constraint Weight Validation
        
        Property: For any constraint with empty or whitespace-only name,
        the system should reject it.
        
        **Validates: Requirements 2.2**
        """
        # Empty or whitespace-only names should be rejected
        with pytest.raises(ValueError, match="Constraint name cannot be empty"):
            Constraint(name=empty_name, weight=5)
    
    @given(st.text(min_size=1).filter(lambda x: x.strip()))
    def test_constraint_name_validation_valid_property(self, valid_name):
        """
        Feature: tech-referee, Property 2: Constraint Weight Validation
        
        Property: For any constraint with non-empty name,
        the system should accept it.
        
        **Validates: Requirements 2.2**
        """
        # Non-empty names should be accepted
        constraint = Constraint(name=valid_name, weight=5)
        assert constraint.name == valid_name
        assert constraint.name.strip()  # Ensure it's not just whitespace
    
    @given(st.floats(min_value=0.0, max_value=1.0))
    def test_normalized_weight_valid_range_property(self, normalized_weight):
        """
        Feature: tech-referee, Property 2: Constraint Weight Validation
        
        Property: For any normalized weight in valid range (0-1),
        the system should accept it.
        
        **Validates: Requirements 2.2**
        """
        constraint = Constraint(name="Test", weight=5)
        constraint.normalized_weight = normalized_weight
        assert constraint.normalized_weight == normalized_weight
        assert 0 <= constraint.normalized_weight <= 1
    
    @given(st.floats().filter(lambda x: x < 0 or x > 1))
    def test_normalized_weight_invalid_range_property(self, invalid_weight):
        """
        Feature: tech-referee, Property 2: Constraint Weight Validation
        
        Property: For any normalized weight outside valid range (0-1),
        the system should reject it.
        
        **Validates: Requirements 2.2**
        """
        constraint = Constraint(name="Test", weight=5)
        with pytest.raises(ValueError, match="Normalized weight must be between 0 and 1"):
            constraint.normalized_weight = invalid_weight


class TestRatingProperties:
    """Property-based tests for Rating validation."""
    
    @given(st.integers(min_value=1, max_value=10))
    def test_rating_range_validation_property(self, rating_value):
        """
        Feature: tech-referee, Property 4: Rating Range Validation
        
        Property: For any performance rating input within valid range (1-10),
        the system should accept it.
        
        **Validates: Requirements 3.2, 6.4**
        """
        # Valid ratings (1-10) should be accepted
        rating = Rating(
            constraint_name="Test Constraint",
            tech_option="Test Tech",
            rating=rating_value
        )
        assert rating.rating == rating_value
        assert 1 <= rating.rating <= 10
    
    @given(st.integers().filter(lambda x: x < 1 or x > 10))
    def test_rating_range_validation_invalid_property(self, invalid_rating):
        """
        Feature: tech-referee, Property 4: Rating Range Validation
        
        Property: For any performance rating input outside valid range,
        the system should reject it with appropriate error message.
        
        **Validates: Requirements 3.2, 6.4**
        """
        # Invalid ratings (outside 1-10) should be rejected
        with pytest.raises(ValueError, match="Rating must be between 1 and 10"):
            Rating(
                constraint_name="Test Constraint",
                tech_option="Test Tech",
                rating=invalid_rating
            )
    
    @given(
        st.text(min_size=1).filter(lambda x: x.strip()),
        st.text(min_size=1).filter(lambda x: x.strip()),
        st.integers(min_value=1, max_value=10)
    )
    def test_rating_creation_valid_inputs_property(self, constraint_name, tech_option, rating_value):
        """
        Feature: tech-referee, Property 4: Rating Range Validation
        
        Property: For any valid combination of non-empty names and valid rating,
        the system should create a valid Rating object.
        
        **Validates: Requirements 3.2, 6.4**
        """
        rating = Rating(
            constraint_name=constraint_name,
            tech_option=tech_option,
            rating=rating_value
        )
        assert rating.constraint_name == constraint_name
        assert rating.tech_option == tech_option
        assert rating.rating == rating_value
        assert rating.constraint_name.strip()
        assert rating.tech_option.strip()
        assert 1 <= rating.rating <= 10
    
    @given(
        st.integers(min_value=1, max_value=10),
        st.floats(min_value=0.0, max_value=1.0)
    )
    def test_weighted_score_calculation_property(self, rating_value, normalized_weight):
        """
        Feature: tech-referee, Property 4: Rating Range Validation
        
        Property: For any valid rating and normalized weight,
        the weighted score should equal rating * normalized_weight.
        
        **Validates: Requirements 3.2, 6.4**
        """
        rating = Rating(
            constraint_name="Test Constraint",
            tech_option="Test Tech",
            rating=rating_value
        )
        
        expected_score = rating_value * normalized_weight
        calculated_score = rating.calculate_weighted_score(normalized_weight)
        
        assert calculated_score == expected_score
        assert rating.weighted_score == expected_score
        assert 0 <= calculated_score <= 10  # Score should be within reasonable bounds
    
    @given(st.text().filter(lambda x: not x.strip()))
    def test_rating_empty_names_property(self, empty_name):
        """
        Feature: tech-referee, Property 4: Rating Range Validation
        
        Property: For any rating with empty or whitespace-only names,
        the system should reject it.
        
        **Validates: Requirements 3.2, 6.4**
        """
        # Test empty constraint name
        with pytest.raises(ValueError, match="Constraint name cannot be empty"):
            Rating(
                constraint_name=empty_name,
                tech_option="Valid Tech",
                rating=5
            )
        
        # Test empty tech option name
        with pytest.raises(ValueError, match="Tech option name cannot be empty"):
            Rating(
                constraint_name="Valid Constraint",
                tech_option=empty_name,
                rating=5
            )