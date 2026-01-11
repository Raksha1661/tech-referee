"""
Integration tests for The Referee CLI tool.

These tests verify that all components work together correctly
in the complete workflow from input to output.
"""

import pytest
import tempfile
import os
import json
from unittest.mock import patch, MagicMock
from click.testing import CliRunner

from tech_referee.cli import main
from tech_referee.input_collector import InputCollector
from tech_referee.scoring import WeightedSumCalculator, RecommendationEngine
from tech_referee.presentation import ResultsPresenter
from tech_referee.export import ExportManager
from tech_referee.models import Constraint, Rating
from rich.console import Console


class TestWorkflowIntegration:
    """Integration tests for complete workflow."""
    
    def test_complete_workflow_programmatic(self):
        """Test complete workflow using programmatic interface."""
        # Create test data
        tech_options = ("React", "Vue")
        
        constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Learning Curve", weight=6),
            Constraint(name="Community Support", weight=7)
        ]
        
        # Set normalized weights (normally done by WeightedSumCalculator)
        total_weight = sum(c.weight for c in constraints)
        for constraint in constraints:
            constraint.normalized_weight = constraint.weight / total_weight
        
        ratings = [
            Rating(constraint_name="Performance", tech_option="React", rating=8),
            Rating(constraint_name="Performance", tech_option="Vue", rating=7),
            Rating(constraint_name="Learning Curve", tech_option="React", rating=6),
            Rating(constraint_name="Learning Curve", tech_option="Vue", rating=8),
            Rating(constraint_name="Community Support", tech_option="React", rating=9),
            Rating(constraint_name="Community Support", tech_option="Vue", rating=7),
        ]
        
        # Test scoring workflow
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        score_breakdowns = calculator.calculate_weighted_scores()
        
        # Verify score calculation
        assert len(score_breakdowns) == 2
        assert "React" in score_breakdowns
        assert "Vue" in score_breakdowns
        
        react_score = score_breakdowns["React"].total_score
        vue_score = score_breakdowns["Vue"].total_score
        
        # React should win based on the test data
        assert react_score > vue_score
        
        # Test recommendation generation
        engine = RecommendationEngine()
        results = engine.generate_recommendation(score_breakdowns, constraints)
        
        # Verify recommendation
        assert results.winner == "React"
        assert results.tech_options == tech_options
        assert results.score_difference > 0
        assert results.confidence_level in ["low", "medium", "high"]
        
        # Test presentation (should not raise errors)
        console = Console()
        presenter = ResultsPresenter(console)
        presenter.present_complete_results(results, constraints)
        
        # Test export
        with tempfile.TemporaryDirectory() as temp_dir:
            export_manager = ExportManager(temp_dir)
            exported_files = export_manager.export_results(
                results, 
                constraints, 
                formats=['json', 'markdown']
            )
            
            # Verify export files
            assert 'json' in exported_files
            assert 'markdown' in exported_files
            
            for format_name, filepath in exported_files.items():
                assert os.path.exists(filepath)
                assert os.path.getsize(filepath) > 0
                
            # Verify JSON content
            with open(exported_files['json'], 'r') as f:
                json_data = json.load(f)
            
            assert json_data['results']['winner'] == "React"
            assert json_data['comparison']['technology_options']['option_1'] == "React"
            assert json_data['comparison']['technology_options']['option_2'] == "Vue"
    
    def test_error_handling_workflow(self):
        """Test error handling in the workflow."""
        # Test with invalid constraints (empty list)
        calculator = WeightedSumCalculator()
        
        with pytest.raises(ValueError, match="Must set constraints and ratings"):
            calculator.calculate_weighted_scores()
        
        # Test with mismatched ratings
        constraints = [Constraint(name="Performance", weight=8)]
        ratings = [Rating(constraint_name="NonExistent", tech_option="React", rating=8)]
        
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        
        # This should handle missing ratings gracefully
        score_breakdowns = calculator.calculate_weighted_scores()
        
        # The system creates a breakdown for the tech option even with missing constraint
        # but the score should be 0 for the missing constraint
        assert len(score_breakdowns) == 1  # One tech option (React)
        assert "React" in score_breakdowns
        react_breakdown = score_breakdowns["React"]
        assert react_breakdown.total_score == 0.0  # No valid constraint matches
    
    def test_cli_help_command(self):
        """Test CLI help command."""
        runner = CliRunner()
        result = runner.invoke(main, ['--help'])
        
        assert result.exit_code == 0
        assert "The Referee" in result.output
        assert "Analysis" in result.output  # Part of "Multi-Criteria Decision Analysis"
        assert "--output-dir" in result.output
        assert "--no-export" in result.output
    
    def test_cli_version_command(self):
        """Test CLI version command."""
        runner = CliRunner()
        result = runner.invoke(main, ['--version'])
        
        assert result.exit_code == 0
        # Version should be displayed
        assert "version" in result.output.lower() or "0.1.0" in result.output
    
    @patch('tech_referee.cli.InputCollector')
    @patch('tech_referee.cli.ExportManager')
    def test_cli_no_export_flag(self, mock_export_manager, mock_input_collector):
        """Test CLI with --no-export flag."""
        # Mock input collector to return test data
        mock_collector = MagicMock()
        mock_input_collector.return_value = mock_collector
        
        mock_collector.collect_tech_options.return_value = ("React", "Vue")
        mock_collector.collect_constraints.return_value = [
            Constraint(name="Performance", weight=8)
        ]
        mock_collector.collect_ratings.return_value = [
            Rating(constraint_name="Performance", tech_option="React", rating=8),
            Rating(constraint_name="Performance", tech_option="Vue", rating=7)
        ]
        
        runner = CliRunner()
        result = runner.invoke(main, ['--no-export'])
        
        # Should complete without calling export manager
        assert result.exit_code == 0
        assert "Comparison completed!" in result.output
        mock_export_manager.assert_not_called()
    
    @patch('tech_referee.cli.InputCollector')
    def test_cli_keyboard_interrupt(self, mock_input_collector):
        """Test CLI handling of keyboard interrupt."""
        # Mock input collector to raise KeyboardInterrupt
        mock_collector = MagicMock()
        mock_input_collector.return_value = mock_collector
        mock_collector.collect_tech_options.side_effect = KeyboardInterrupt()
        
        runner = CliRunner()
        result = runner.invoke(main, [])
        
        # Should handle KeyboardInterrupt gracefully
        assert result.exit_code == 1  # click.Abort() returns exit code 1
        assert "Operation cancelled by user" in result.output
    
    def test_export_workflow_integration(self):
        """Test export workflow integration with different formats."""
        # Create test results
        from tech_referee.scoring import ScoreBreakdown, ComparisonResults
        
        constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Budget", weight=6)
        ]
        
        # Set normalized weights
        total_weight = sum(c.weight for c in constraints)
        for constraint in constraints:
            constraint.normalized_weight = constraint.weight / total_weight
        
        score_breakdowns = {
            "React": ScoreBreakdown(
                tech_option="React",
                total_score=7.5,
                constraint_scores={"Performance": 4.0, "Budget": 3.5},
                raw_ratings={"Performance": 8, "Budget": 7}
            ),
            "Vue": ScoreBreakdown(
                tech_option="Vue", 
                total_score=6.8,
                constraint_scores={"Performance": 3.2, "Budget": 3.6},
                raw_ratings={"Performance": 6, "Budget": 9}
            )
        }
        
        results = ComparisonResults(
            tech_options=("React", "Vue"),
            score_breakdowns=list(score_breakdowns.values()),
            winner="React",
            score_difference=0.7,
            is_marginal=False,
            confidence_level="high",
            reasoning="React is the better choice based on performance.",
            strengths={"React": ["Performance"], "Vue": ["Budget"]}
        )
        
        # Test export in different formats
        with tempfile.TemporaryDirectory() as temp_dir:
            export_manager = ExportManager(temp_dir)
            
            # Test JSON only
            json_files = export_manager.export_results(
                results, constraints, formats=['json']
            )
            assert 'json' in json_files
            assert 'markdown' not in json_files
            
            # Test Markdown only  
            md_files = export_manager.export_results(
                results, constraints, formats=['markdown']
            )
            assert 'markdown' in md_files
            assert 'json' not in md_files
            
            # Test both formats
            both_files = export_manager.export_results(
                results, constraints, formats=['json', 'markdown']
            )
            assert 'json' in both_files
            assert 'markdown' in both_files
            
            # Verify all files exist and have content
            all_files = [json_files, md_files, both_files]
            for file_dict in all_files:
                for filepath in file_dict.values():
                    assert os.path.exists(filepath)
                    assert os.path.getsize(filepath) > 0


class TestComponentIntegration:
    """Test integration between specific components."""
    
    def test_input_collector_to_scoring_integration(self):
        """Test data flow from input collector to scoring system."""
        # This would normally be done through user input, but we'll test programmatically
        collector = InputCollector()
        
        # Manually set up data as if collected from user
        tech_options = ("Python", "JavaScript")
        constraints = [
            Constraint(name="Performance", weight=7),
            Constraint(name="Ecosystem", weight=8)
        ]
        
        # Set normalized weights
        total_weight = sum(c.weight for c in constraints)
        for constraint in constraints:
            constraint.normalized_weight = constraint.weight / total_weight
        ratings = [
            Rating(constraint_name="Performance", tech_option="Python", rating=8),
            Rating(constraint_name="Performance", tech_option="JavaScript", rating=6),
            Rating(constraint_name="Ecosystem", tech_option="Python", rating=9),
            Rating(constraint_name="Ecosystem", tech_option="JavaScript", rating=8)
        ]
        
        # Test that scoring system can process this data
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        
        score_breakdowns = calculator.calculate_weighted_scores()
        
        # Verify integration
        assert len(score_breakdowns) == 2
        assert "Python" in score_breakdowns
        assert "JavaScript" in score_breakdowns
        
        # Python should win based on the ratings
        python_score = score_breakdowns["Python"].total_score
        js_score = score_breakdowns["JavaScript"].total_score
        assert python_score > js_score
    
    def test_scoring_to_presentation_integration(self):
        """Test data flow from scoring to presentation."""
        from tech_referee.scoring import ScoreBreakdown, ComparisonResults
        
        # Create test score breakdowns
        score_breakdowns = {
            "Option A": ScoreBreakdown(
                tech_option="Option A",
                total_score=8.2,
                constraint_scores={"Speed": 4.0, "Cost": 4.2},
                raw_ratings={"Speed": 8, "Cost": 7}
            ),
            "Option B": ScoreBreakdown(
                tech_option="Option B",
                total_score=7.1,
                constraint_scores={"Speed": 3.5, "Cost": 3.6},
                raw_ratings={"Speed": 7, "Cost": 6}
            )
        }
        
        constraints = [
            Constraint(name="Speed", weight=5),
            Constraint(name="Cost", weight=6)
        ]
        
        # Set normalized weights
        total_weight = sum(c.weight for c in constraints)
        for constraint in constraints:
            constraint.normalized_weight = constraint.weight / total_weight
        
        # Generate recommendation
        engine = RecommendationEngine()
        results = engine.generate_recommendation(score_breakdowns, constraints)
        
        # Test presentation can handle the results
        console = Console()
        presenter = ResultsPresenter(console)
        
        # This should not raise any errors
        presenter.present_complete_results(results, constraints)
        
        # Verify the results make sense
        assert results.winner == "Option A"
        assert results.score_difference > 0
    
    def test_presentation_to_export_integration(self):
        """Test that export can handle presentation-ready data."""
        from tech_referee.scoring import ScoreBreakdown, ComparisonResults
        
        # Create comprehensive test data
        constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Maintainability", weight=6),
            Constraint(name="Cost", weight=7)
        ]
        
        # Set normalized weights
        total_weight = sum(c.weight for c in constraints)
        for constraint in constraints:
            constraint.normalized_weight = constraint.weight / total_weight
        
        score_breakdowns = [
            ScoreBreakdown(
                tech_option="Solution X",
                total_score=7.8,
                constraint_scores={"Performance": 3.8, "Maintainability": 2.4, "Cost": 1.6},
                raw_ratings={"Performance": 9, "Maintainability": 6, "Cost": 4}
            ),
            ScoreBreakdown(
                tech_option="Solution Y",
                total_score=6.9,
                constraint_scores={"Performance": 2.7, "Maintainability": 2.9, "Cost": 1.3},
                raw_ratings={"Performance": 6, "Maintainability": 8, "Cost": 3}
            )
        ]
        
        results = ComparisonResults(
            tech_options=("Solution X", "Solution Y"),
            score_breakdowns=score_breakdowns,
            winner="Solution X",
            score_difference=0.9,
            is_marginal=False,
            confidence_level="high",
            reasoning="Solution X provides better overall performance.",
            strengths={
                "Solution X": ["Performance"],
                "Solution Y": ["Maintainability"]
            }
        )
        
        # Test export integration
        with tempfile.TemporaryDirectory() as temp_dir:
            export_manager = ExportManager(temp_dir)
            exported_files = export_manager.export_results(
                results, constraints, formats=['json', 'markdown']
            )
            
            # Verify export worked
            assert len(exported_files) == 2
            
            # Verify JSON structure
            with open(exported_files['json'], 'r') as f:
                json_data = json.load(f)
            
            assert json_data['results']['winner'] == "Solution X"
            assert len(json_data['comparison']['constraints']) == 3
            assert json_data['results']['confidence_level'] == "high"
            
            # Verify Markdown content
            with open(exported_files['markdown'], 'r') as f:
                md_content = f.read()
            
            assert "Solution X" in md_content
            assert "Solution Y" in md_content
            assert "Performance" in md_content
            assert "Maintainability" in md_content
            assert "Cost" in md_content