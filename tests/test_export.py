"""
Unit tests for export functionality.
"""

import pytest
import json
import tempfile
import os
from pathlib import Path
from unittest.mock import patch
from tech_referee.export import JSONExportManager, MarkdownExportManager, ExportManager
from tech_referee.scoring import ComparisonResults, ScoreBreakdown
from tech_referee.models import Constraint


class TestJSONExportManager:
    """Test cases for JSONExportManager class."""
    
    def test_init_default_dir(self):
        """Test JSON export manager initialization with default directory."""
        exporter = JSONExportManager()
        assert exporter.output_dir == Path(".")
    
    def test_init_custom_dir(self):
        """Test JSON export manager initialization with custom directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            exporter = JSONExportManager(temp_dir)
            assert exporter.output_dir == Path(temp_dir)
    
    def test_export_comparison(self):
        """Test JSON export of comparison results."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test data
            constraints = [
                Constraint(name="Performance", weight=8),
                Constraint(name="Budget", weight=6)
            ]
            constraints[0].normalized_weight = 0.571
            constraints[1].normalized_weight = 0.429
            
            score_breakdowns = [
                ScoreBreakdown(
                    tech_option="React",
                    total_score=7.0,
                    constraint_scores={"Performance": 4.57, "Budget": 2.43},
                    raw_ratings={"Performance": 8, "Budget": 4}
                ),
                ScoreBreakdown(
                    tech_option="Vue",
                    total_score=6.0,
                    constraint_scores={"Performance": 3.43, "Budget": 2.57},
                    raw_ratings={"Performance": 6, "Budget": 6}
                )
            ]
            
            results = ComparisonResults(
                tech_options=("React", "Vue"),
                score_breakdowns=score_breakdowns,
                winner="React",
                score_difference=1.0,
                is_marginal=False,
                confidence_level="medium",
                reasoning="React is better",
                strengths={"React": ["Performance"], "Vue": ["Budget"]}
            )
            
            # Export to JSON
            exporter = JSONExportManager(temp_dir)
            filepath = exporter.export_comparison(results, constraints)
            
            # Verify file was created
            assert os.path.exists(filepath)
            assert filepath.endswith('.json')
            assert 'React-vs-Vue' in filepath
            
            # Verify JSON content
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            assert data['metadata']['tool_name'] == "The Referee"
            assert data['comparison']['technology_options']['option_1'] == "React"
            assert data['comparison']['technology_options']['option_2'] == "Vue"
            assert len(data['comparison']['constraints']) == 2
            assert data['results']['winner'] == "React"
            assert data['results']['confidence_level'] == "medium"
    
    def test_prepare_export_data(self):
        """Test export data preparation."""
        constraints = [Constraint(name="Test", weight=5)]
        constraints[0].normalized_weight = 1.0
        
        score_breakdowns = [
            ScoreBreakdown("React", 5.0, {"Test": 5.0}, {"Test": 5}),
            ScoreBreakdown("Vue", 4.0, {"Test": 4.0}, {"Test": 4})
        ]
        
        results = ComparisonResults(
            tech_options=("React", "Vue"),
            score_breakdowns=score_breakdowns,
            winner="React",
            score_difference=1.0,
            is_marginal=False,
            confidence_level="high",
            reasoning="Test reasoning",
            strengths={}
        )
        
        exporter = JSONExportManager()
        data = exporter._prepare_export_data(results, constraints)
        
        # Verify structure
        assert 'metadata' in data
        assert 'comparison' in data
        assert 'results' in data
        assert 'summary' in data
        
        # Verify content
        assert data['comparison']['technology_options']['option_1'] == "React"
        assert data['results']['winner'] == "React"
        assert data['summary']['total_constraints'] == 1


class TestMarkdownExportManager:
    """Test cases for MarkdownExportManager class."""
    
    def test_init_default_dir(self):
        """Test Markdown export manager initialization with default directory."""
        exporter = MarkdownExportManager()
        assert exporter.output_dir == Path(".")
    
    def test_export_comparison(self):
        """Test Markdown export of comparison results."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test data
            constraints = [Constraint(name="Performance", weight=8)]
            constraints[0].normalized_weight = 1.0
            
            score_breakdowns = [
                ScoreBreakdown("React", 8.0, {"Performance": 8.0}, {"Performance": 8}),
                ScoreBreakdown("Vue", 6.0, {"Performance": 6.0}, {"Performance": 6})
            ]
            
            results = ComparisonResults(
                tech_options=("React", "Vue"),
                score_breakdowns=score_breakdowns,
                winner="React",
                score_difference=2.0,
                is_marginal=False,
                confidence_level="high",
                reasoning="React performs better",
                strengths={"React": ["Performance"]}
            )
            
            # Export to Markdown
            exporter = MarkdownExportManager(temp_dir)
            filepath = exporter.export_comparison(results, constraints)
            
            # Verify file was created
            assert os.path.exists(filepath)
            assert filepath.endswith('.md')
            assert 'React-vs-Vue' in filepath
            
            # Verify Markdown content
            with open(filepath, 'r') as f:
                content = f.read()
            
            assert "# Technology Comparison: React vs Vue" in content
            assert "**Winner:** React" in content
            assert "**Confidence:** High" in content
            assert "React performs better" in content
            assert "| Constraint |" in content  # Table header
    
    def test_generate_comparison_table(self):
        """Test Markdown table generation."""
        constraints = [Constraint(name="Performance", weight=8)]
        constraints[0].normalized_weight = 1.0
        
        score_breakdowns = [
            ScoreBreakdown("React", 8.0, {"Performance": 8.0}, {"Performance": 8}),
            ScoreBreakdown("Vue", 6.0, {"Performance": 6.0}, {"Performance": 6})
        ]
        
        results = ComparisonResults(
            tech_options=("React", "Vue"),
            score_breakdowns=score_breakdowns,
            winner="React",
            score_difference=2.0,
            is_marginal=False,
            confidence_level="high",
            reasoning="Test",
            strengths={}
        )
        
        exporter = MarkdownExportManager()
        table_lines = exporter._generate_comparison_table(results, constraints)
        
        # Verify table structure
        assert len(table_lines) >= 3  # Header, separator, at least one row
        assert "| Constraint |" in table_lines[0]
        assert "|------------|" in table_lines[1]
        assert "| Performance |" in table_lines[2]
        assert "| **TOTAL SCORE** |" in table_lines[-1]


class TestExportManager:
    """Test cases for ExportManager class."""
    
    def test_init(self):
        """Test export manager initialization."""
        manager = ExportManager()
        assert manager.json_exporter is not None
        assert manager.markdown_exporter is not None
    
    def test_export_results_both_formats(self):
        """Test exporting results in both formats."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test data
            constraints = [Constraint(name="Test", weight=5)]
            constraints[0].normalized_weight = 1.0
            
            score_breakdowns = [
                ScoreBreakdown("React", 5.0, {"Test": 5.0}, {"Test": 5}),
                ScoreBreakdown("Vue", 4.0, {"Test": 4.0}, {"Test": 4})
            ]
            
            results = ComparisonResults(
                tech_options=("React", "Vue"),
                score_breakdowns=score_breakdowns,
                winner="React",
                score_difference=1.0,
                is_marginal=False,
                confidence_level="medium",
                reasoning="Test reasoning",
                strengths={}
            )
            
            # Export in both formats
            manager = ExportManager(temp_dir)
            exported_files = manager.export_results(results, constraints)
            
            # Verify both files were created
            assert 'json' in exported_files
            assert 'markdown' in exported_files
            assert os.path.exists(exported_files['json'])
            assert os.path.exists(exported_files['markdown'])
    
    def test_export_results_single_format(self):
        """Test exporting results in single format."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create minimal test data
            constraints = [Constraint(name="Test", weight=5)]
            constraints[0].normalized_weight = 1.0
            
            score_breakdowns = [
                ScoreBreakdown("React", 5.0, {"Test": 5.0}, {"Test": 5}),
                ScoreBreakdown("Vue", 4.0, {"Test": 4.0}, {"Test": 4})
            ]
            
            results = ComparisonResults(
                tech_options=("React", "Vue"),
                score_breakdowns=score_breakdowns,
                winner="React",
                score_difference=1.0,
                is_marginal=False,
                confidence_level="medium",
                reasoning="Test reasoning",
                strengths={}
            )
            
            # Export only JSON
            manager = ExportManager(temp_dir)
            exported_files = manager.export_results(results, constraints, formats=['json'])
            
            # Verify only JSON file was created
            assert 'json' in exported_files
            assert 'markdown' not in exported_files
            assert os.path.exists(exported_files['json'])
    
    @patch('click.confirm')
    def test_prompt_for_export_declined(self, mock_confirm):
        """Test export prompt when user declines."""
        mock_confirm.return_value = False
        
        # Create minimal test data
        constraints = [Constraint(name="Test", weight=5)]
        score_breakdowns = [ScoreBreakdown("React", 5.0, {}, {})]
        results = ComparisonResults(("React", "Vue"), score_breakdowns, "React", 1.0, False, "high", "Test", {})
        
        manager = ExportManager()
        result = manager.prompt_for_export(results, constraints)
        
        assert result is None
    
    @patch('click.confirm')
    @patch('click.echo')
    def test_prompt_for_export_accepted(self, mock_echo, mock_confirm):
        """Test export prompt when user accepts."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Mock user responses: yes to export, yes to JSON, yes to Markdown
            mock_confirm.side_effect = [True, True, True]
            
            # Create test data
            constraints = [Constraint(name="Test", weight=5)]
            constraints[0].normalized_weight = 1.0
            
            score_breakdowns = [
                ScoreBreakdown("React", 5.0, {"Test": 5.0}, {"Test": 5}),
                ScoreBreakdown("Vue", 4.0, {"Test": 4.0}, {"Test": 4})
            ]
            
            results = ComparisonResults(
                tech_options=("React", "Vue"),
                score_breakdowns=score_breakdowns,
                winner="React",
                score_difference=1.0,
                is_marginal=False,
                confidence_level="medium",
                reasoning="Test reasoning",
                strengths={}
            )
            
            manager = ExportManager(temp_dir)
            exported_files = manager.prompt_for_export(results, constraints)
            
            # Verify files were exported
            assert exported_files is not None
            assert 'json' in exported_files
            assert 'markdown' in exported_files