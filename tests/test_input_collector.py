"""
Unit tests for input collection system.
"""

import pytest
from unittest.mock import patch, MagicMock
from tech_referee.input_collector import InputCollector
from tech_referee.models import Constraint, Rating


class TestInputCollector:
    """Test cases for InputCollector class."""
    
    def test_init(self):
        """Test InputCollector initialization."""
        collector = InputCollector()
        assert collector.tech_options == ("", "")
        assert collector.constraints == []
        assert collector.ratings == []
    
    @patch('click.prompt')
    @patch('click.echo')
    def test_collect_tech_options_valid(self, mock_echo, mock_prompt):
        """Test collecting valid technology options."""
        mock_prompt.side_effect = ["React", "Vue"]
        
        collector = InputCollector()
        result = collector.collect_tech_options()
        
        assert result == ("React", "Vue")
        assert collector.tech_options == ("React", "Vue")
    
    @patch('click.prompt')
    @patch('click.echo')
    def test_collect_tech_options_empty_retry(self, mock_echo, mock_prompt):
        """Test that empty inputs are rejected and retried."""
        # First attempt: empty first option, second attempt: success
        mock_prompt.side_effect = ["", "React", "Vue"]
        
        collector = InputCollector()
        result = collector.collect_tech_options()
        
        assert result == ("React", "Vue")
        # Should have prompted 3 times (empty, React, Vue)
        assert mock_prompt.call_count == 3
    
    @patch('click.prompt')
    @patch('click.echo')
    def test_collect_tech_options_identical_retry(self, mock_echo, mock_prompt):
        """Test that identical options are rejected and retried."""
        # First attempt: identical options, second attempt: success
        mock_prompt.side_effect = ["React", "react", "React", "Vue"]
        
        collector = InputCollector()
        result = collector.collect_tech_options()
        
        assert result == ("React", "Vue")
        # Should have prompted 4 times (React, react, React, Vue)
        assert mock_prompt.call_count == 4
    
    @patch('click.confirm')
    @patch('click.echo')
    def test_collect_constraints_use_defaults(self, mock_echo, mock_confirm):
        """Test collecting constraints using defaults."""
        mock_confirm.side_effect = [True, False, False]  # Use defaults, don't modify weights, don't add more
        
        collector = InputCollector()
        result = collector.collect_constraints()
        
        assert len(result) == 3
        assert result[0].name == "Budget"
        assert result[1].name == "Performance"
        assert result[2].name == "Learning Curve"
        assert all(1 <= c.weight <= 10 for c in result)
    
    @patch('click.confirm')
    @patch('click.prompt')
    @patch('click.echo')
    def test_collect_constraints_custom(self, mock_echo, mock_prompt, mock_confirm):
        """Test collecting custom constraints."""
        mock_confirm.side_effect = [False, False]  # Don't use defaults, don't add more
        mock_prompt.side_effect = [
            "Security",  # constraint name
            8,           # weight
            "Data protection and privacy"  # description
        ]
        
        collector = InputCollector()
        result = collector.collect_constraints()
        
        assert len(result) == 1
        assert result[0].name == "Security"
        assert result[0].weight == 8
        assert result[0].description == "Data protection and privacy"
    
    @patch('click.confirm')
    @patch('click.prompt')
    @patch('click.echo')
    def test_collect_constraints_no_constraints_fallback(self, mock_echo, mock_prompt, mock_confirm):
        """Test fallback when no constraints are defined."""
        # Don't use defaults, add one constraint but then don't add more
        mock_confirm.side_effect = [False, False]  # Don't use defaults, don't add more after first
        mock_prompt.side_effect = [
            "Test Constraint",  # constraint name
            5,                  # weight
            ""                  # description (empty)
        ]
        
        collector = InputCollector()
        result = collector.collect_constraints()
        
        assert len(result) == 1
        assert result[0].name == "Test Constraint"
        assert result[0].weight == 5
    
    @patch('click.prompt')
    @patch('click.echo')
    def test_collect_ratings_valid(self, mock_echo, mock_prompt):
        """Test collecting valid ratings."""
        # Setup collector with tech options and constraints
        collector = InputCollector()
        collector.tech_options = ("React", "Vue")
        collector.constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Learning Curve", weight=6)
        ]
        
        # Mock ratings: React=7,8 Vue=6,9 for Performance,Learning Curve
        mock_prompt.side_effect = [7, 6, 8, 9]
        
        result = collector.collect_ratings()
        
        assert len(result) == 4  # 2 constraints × 2 technologies
        
        # Check that all ratings are created correctly
        ratings_dict = {(r.constraint_name, r.tech_option): r.rating for r in result}
        assert ratings_dict[("Performance", "React")] == 7
        assert ratings_dict[("Performance", "Vue")] == 6
        assert ratings_dict[("Learning Curve", "React")] == 8
        assert ratings_dict[("Learning Curve", "Vue")] == 9
    
    def test_collect_ratings_no_setup_error(self):
        """Test that collect_ratings fails without proper setup."""
        collector = InputCollector()
        
        with pytest.raises(ValueError, match="Must collect tech options and constraints"):
            collector.collect_ratings()
    
    @patch('click.prompt')
    def test_prompt_for_weight_valid(self, mock_prompt):
        """Test weight prompting with valid input."""
        mock_prompt.return_value = 7
        
        collector = InputCollector()
        result = collector._prompt_for_weight("Test weight")
        
        assert result == 7
    
    @patch('click.prompt')
    @patch('click.echo')
    def test_prompt_for_weight_invalid_retry(self, mock_echo, mock_prompt):
        """Test weight prompting with invalid input retry."""
        mock_prompt.side_effect = [0, 11, 7]  # Invalid low, invalid high, valid
        
        collector = InputCollector()
        result = collector._prompt_for_weight("Test weight")
        
        assert result == 7
        assert mock_prompt.call_count == 3
    
    @patch('click.prompt')
    def test_prompt_for_rating_valid(self, mock_prompt):
        """Test rating prompting with valid input."""
        mock_prompt.return_value = 8
        
        collector = InputCollector()
        result = collector._prompt_for_rating("Test rating")
        
        assert result == 8
    
    @patch('click.prompt')
    @patch('click.echo')
    def test_prompt_for_rating_invalid_retry(self, mock_echo, mock_prompt):
        """Test rating prompting with invalid input retry."""
        mock_prompt.side_effect = [0, 11, 8]  # Invalid low, invalid high, valid
        
        collector = InputCollector()
        result = collector._prompt_for_rating("Test rating")
        
        assert result == 8
        assert mock_prompt.call_count == 3
    
    def test_get_collected_data(self):
        """Test getting collected data in structured format."""
        collector = InputCollector()
        collector.tech_options = ("React", "Vue")
        collector.constraints = [Constraint(name="Performance", weight=8)]
        collector.ratings = [
            Rating(constraint_name="Performance", tech_option="React", rating=7)
        ]
        
        result = collector.get_collected_data()
        
        assert result["tech_options"] == ("React", "Vue")
        assert len(result["constraints"]) == 1
        assert result["constraints"][0].name == "Performance"
        assert len(result["ratings"]) == 1
        assert result["ratings"][0].rating == 7