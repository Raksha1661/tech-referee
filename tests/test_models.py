"""
Unit tests for core data models.
"""

import pytest
from tech_referee.models import Constraint, Rating


class TestConstraint:
    """Test cases for the Constraint data class."""
    
    def test_valid_constraint_creation(self):
        """Test creating a valid constraint."""
        constraint = Constraint(name="Performance", weight=8, description="System performance")
        assert constraint.name == "Performance"
        assert constraint.weight == 8
        assert constraint.description == "System performance"
        assert constraint.normalized_weight is None  # Not set initially
    
    def test_constraint_weight_validation_valid_range(self):
        """Test that valid weights (1-10) are accepted."""
        for weight in range(1, 11):
            constraint = Constraint(name="Test", weight=weight)
            assert constraint.weight == weight
    
    def test_constraint_weight_validation_invalid_low(self):
        """Test that weights below 1 are rejected."""
        with pytest.raises(ValueError, match="Weight must be between 1 and 10"):
            Constraint(name="Test", weight=0)
    
    def test_constraint_weight_validation_invalid_high(self):
        """Test that weights above 10 are rejected."""
        with pytest.raises(ValueError, match="Weight must be between 1 and 10"):
            Constraint(name="Test", weight=11)
    
    def test_constraint_weight_validation_non_integer(self):
        """Test that non-integer weights are rejected."""
        with pytest.raises(ValueError, match="Weight must be an integer"):
            Constraint(name="Test", weight=5.5)
    
    def test_constraint_name_validation_empty(self):
        """Test that empty names are rejected."""
        with pytest.raises(ValueError, match="Constraint name cannot be empty"):
            Constraint(name="", weight=5)
    
    def test_constraint_name_validation_whitespace(self):
        """Test that whitespace-only names are rejected."""
        with pytest.raises(ValueError, match="Constraint name cannot be empty"):
            Constraint(name="   ", weight=5)
    
    def test_constraint_name_validation_non_string(self):
        """Test that non-string names are rejected."""
        with pytest.raises(ValueError, match="Name must be a string"):
            Constraint(name=123, weight=5)
    
    def test_normalized_weight_property(self):
        """Test normalized weight property getter and setter."""
        constraint = Constraint(name="Test", weight=5)
        
        # Test setter with valid value
        constraint.normalized_weight = 0.5
        assert constraint.normalized_weight == 0.5
        
        # Test setter with invalid values
        with pytest.raises(ValueError, match="Normalized weight must be between 0 and 1"):
            constraint.normalized_weight = -0.1
        
        with pytest.raises(ValueError, match="Normalized weight must be between 0 and 1"):
            constraint.normalized_weight = 1.1


class TestRating:
    """Test cases for the Rating data class."""
    
    def test_valid_rating_creation(self):
        """Test creating a valid rating."""
        rating = Rating(
            constraint_name="Performance",
            tech_option="React",
            rating=8
        )
        assert rating.constraint_name == "Performance"
        assert rating.tech_option == "React"
        assert rating.rating == 8
        assert rating.weighted_score is None  # Not calculated initially
    
    def test_rating_validation_valid_range(self):
        """Test that valid ratings (1-10) are accepted."""
        for rating_value in range(1, 11):
            rating = Rating(
                constraint_name="Test",
                tech_option="TestTech",
                rating=rating_value
            )
            assert rating.rating == rating_value
    
    def test_rating_validation_invalid_low(self):
        """Test that ratings below 1 are rejected."""
        with pytest.raises(ValueError, match="Rating must be between 1 and 10"):
            Rating(constraint_name="Test", tech_option="TestTech", rating=0)
    
    def test_rating_validation_invalid_high(self):
        """Test that ratings above 10 are rejected."""
        with pytest.raises(ValueError, match="Rating must be between 1 and 10"):
            Rating(constraint_name="Test", tech_option="TestTech", rating=11)
    
    def test_rating_validation_non_integer(self):
        """Test that non-integer ratings are rejected."""
        with pytest.raises(ValueError, match="Rating must be an integer"):
            Rating(constraint_name="Test", tech_option="TestTech", rating=7.5)
    
    def test_constraint_name_validation_empty(self):
        """Test that empty constraint names are rejected."""
        with pytest.raises(ValueError, match="Constraint name cannot be empty"):
            Rating(constraint_name="", tech_option="TestTech", rating=5)
    
    def test_tech_option_validation_empty(self):
        """Test that empty tech option names are rejected."""
        with pytest.raises(ValueError, match="Tech option name cannot be empty"):
            Rating(constraint_name="Test", tech_option="", rating=5)
    
    def test_names_validation_whitespace(self):
        """Test that whitespace-only names are rejected."""
        with pytest.raises(ValueError, match="Constraint name cannot be empty"):
            Rating(constraint_name="   ", tech_option="TestTech", rating=5)
        
        with pytest.raises(ValueError, match="Tech option name cannot be empty"):
            Rating(constraint_name="Test", tech_option="   ", rating=5)
    
    def test_names_validation_non_string(self):
        """Test that non-string names are rejected."""
        with pytest.raises(ValueError, match="Constraint name must be a string"):
            Rating(constraint_name=123, tech_option="TestTech", rating=5)
        
        with pytest.raises(ValueError, match="Tech option must be a string"):
            Rating(constraint_name="Test", tech_option=456, rating=5)
    
    def test_calculate_weighted_score(self):
        """Test weighted score calculation."""
        rating = Rating(constraint_name="Test", tech_option="TestTech", rating=8)
        
        # Test valid calculation
        weighted_score = rating.calculate_weighted_score(0.3)
        assert weighted_score == 2.4  # 8 * 0.3
        assert rating.weighted_score == 2.4
        
        # Test edge cases
        assert rating.calculate_weighted_score(0.0) == 0.0
        assert rating.calculate_weighted_score(1.0) == 8.0
    
    def test_calculate_weighted_score_invalid_weight(self):
        """Test weighted score calculation with invalid normalized weight."""
        rating = Rating(constraint_name="Test", tech_option="TestTech", rating=8)
        
        with pytest.raises(ValueError, match="Normalized weight must be between 0 and 1"):
            rating.calculate_weighted_score(-0.1)
        
        with pytest.raises(ValueError, match="Normalized weight must be between 0 and 1"):
            rating.calculate_weighted_score(1.1)