"""
Unit tests for results presentation system.
"""

import pytest
from io import StringIO
from rich.console import Console
from tech_referee.presentation import TradeOffTableFormatter, RecommendationPresenter, ResultsPresenter
from tech_referee.scoring import ComparisonResults, ScoreBreakdown
from tech_referee.models import Constraint


class TestTradeOffTableFormatter:
    """Test cases for TradeOffTableFormatter class."""
    
    def test_init_default_console(self):
        """Test formatter initialization with default console."""
        formatter = TradeOffTableFormatter()
        assert formatter.console is not None
    
    def test_init_custom_console(self):
        """Test formatter initialization with custom console."""
        console = Console()
        formatter = TradeOffTableFormatter(console)
        assert formatter.console is console
    
    def test_format_comparison_table(self):
        """Test trade-off table formatting."""
        # Create test data
        constraints = [
            Constraint(name="Performance", weight=8),
            Constraint(name="Budget", weight=6)
        ]
        
        # Set normalized weights
        constraints[0].normalized_weight = 0.571  # 8/14
        constraints[1].normalized_weight = 0.429  # 6/14
        
        score_breakdowns = [
            ScoreBreakdown(
                tech_option="React",
                total_score=7.0,
                constraint_scores={"Performance": 4.57, "Budget": 2.43},
                raw_ratings={"Performance": 8, "Budget": 4}
            ),
            ScoreBreakdown(
                tech_option="Vue",
                total_score=6.5,
                constraint_scores={"Performance": 3.43, "Budget": 3.07},
                raw_ratings={"Performance": 6, "Budget": 5}
            )
        ]
        
        results = ComparisonResults(
            tech_options=("React", "Vue"),
            score_breakdowns=score_breakdowns,
            winner="React",
            score_difference=0.5,
            is_marginal=False,
            confidence_level="medium",
            reasoning="React is recommended",
            strengths={"React": ["Performance"], "Vue": ["Budget"]}
        )
        
        formatter = TradeOffTableFormatter()
        table = formatter.format_comparison_table(results, constraints)
        
        # Verify table properties
        assert table.title == "🔍 Technology Comparison Analysis"
        assert len(table.columns) == 5  # Constraint, Weight, React, Vue, Weighted Scores
        assert len(table.rows) == 3  # 2 constraints + 1 total row
    
    def test_display_comparison_table(self):
        """Test table display to console."""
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
            confidence_level="high",
            reasoning="Test reasoning",
            strengths={}
        )
        
        # Capture console output
        console = Console(file=StringIO(), width=80)
        formatter = TradeOffTableFormatter(console)
        
        # Should not raise any exceptions
        formatter.display_comparison_table(results, constraints)
        
        # Verify output was generated
        output = console.file.getvalue()
        assert len(output) > 0


class TestRecommendationPresenter:
    """Test cases for RecommendationPresenter class."""
    
    def test_init_default_console(self):
        """Test presenter initialization with default console."""
        presenter = RecommendationPresenter()
        assert presenter.console is not None
    
    def test_init_custom_console(self):
        """Test presenter initialization with custom console."""
        console = Console()
        presenter = RecommendationPresenter(console)
        assert presenter.console is console
    
    def test_format_recommendation_high_confidence(self):
        """Test recommendation formatting with high confidence."""
        score_breakdowns = [
            ScoreBreakdown("React", 8.0, {}, {}),
            ScoreBreakdown("Vue", 6.0, {}, {})
        ]
        
        results = ComparisonResults(
            tech_options=("React", "Vue"),
            score_breakdowns=score_breakdowns,
            winner="React",
            score_difference=2.0,
            is_marginal=False,
            confidence_level="high",
            reasoning="React is clearly better for your needs.",
            strengths={"React": ["Performance", "Community"], "Vue": ["Learning Curve"]}
        )
        
        presenter = RecommendationPresenter()
        panel = presenter.format_recommendation(results)
        
        # Verify panel properties
        assert panel.title == "🎯 Recommendation"
        assert "RECOMMENDED: React" in str(panel.renderable)
        assert "Confidence: HIGH" in str(panel.renderable)
        assert "React is clearly better" in str(panel.renderable)
    
    def test_format_recommendation_marginal_decision(self):
        """Test recommendation formatting for marginal decision."""
        score_breakdowns = [
            ScoreBreakdown("React", 7.0, {}, {}),
            ScoreBreakdown("Vue", 6.8, {}, {})
        ]
        
        results = ComparisonResults(
            tech_options=("React", "Vue"),
            score_breakdowns=score_breakdowns,
            winner="React",
            score_difference=0.2,
            is_marginal=True,
            confidence_level="low",
            reasoning="This is a very close decision.",
            strengths={"React": ["Performance"], "Vue": ["Budget"]}
        )
        
        presenter = RecommendationPresenter()
        panel = presenter.format_recommendation(results)
        
        # Verify marginal decision formatting
        assert "CLOSE DECISION" in str(panel.renderable)
        assert "Confidence: LOW" in str(panel.renderable)
        assert "very close decision" in str(panel.renderable)
    
    def test_format_summary_stats(self):
        """Test summary statistics formatting."""
        score_breakdowns = [
            ScoreBreakdown("React", 8.0, {}, {}),
            ScoreBreakdown("Vue", 6.0, {}, {})
        ]
        
        results = ComparisonResults(
            tech_options=("React", "Vue"),
            score_breakdowns=score_breakdowns,
            winner="React",
            score_difference=2.0,
            is_marginal=False,
            confidence_level="high",
            reasoning="Test reasoning",
            strengths={}
        )
        
        presenter = RecommendationPresenter()
        table = presenter.format_summary_stats(results)
        
        # Verify table properties
        assert table.title == "📊 Summary Statistics"
        assert len(table.columns) == 2  # Metric, Value
        assert len(table.rows) == 5  # Winner, Score Diff, Percentage, Decision Type, Confidence
    
    def test_display_recommendation(self):
        """Test recommendation display to console."""
        score_breakdowns = [
            ScoreBreakdown("React", 7.0, {}, {}),
            ScoreBreakdown("Vue", 6.0, {}, {})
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
        
        # Capture console output
        console = Console(file=StringIO(), width=80)
        presenter = RecommendationPresenter(console)
        
        # Should not raise any exceptions
        presenter.display_recommendation(results)
        
        # Verify output was generated
        output = console.file.getvalue()
        assert len(output) > 0


class TestResultsPresenter:
    """Test cases for ResultsPresenter class."""
    
    def test_init_default_console(self):
        """Test presenter initialization with default console."""
        presenter = ResultsPresenter()
        assert presenter.console is not None
        assert presenter.table_formatter is not None
        assert presenter.recommendation_presenter is not None
    
    def test_init_custom_console(self):
        """Test presenter initialization with custom console."""
        console = Console()
        presenter = ResultsPresenter(console)
        assert presenter.console is console
    
    def test_present_complete_results(self):
        """Test complete results presentation."""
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
        
        # Capture console output
        console = Console(file=StringIO(), width=80)
        presenter = ResultsPresenter(console)
        
        # Should not raise any exceptions
        presenter.present_complete_results(results, constraints)
        
        # Verify output was generated
        output = console.file.getvalue()
        assert len(output) > 0
        assert "TECHNOLOGY COMPARISON RESULTS" in output
    
    def test_present_comparison_summary(self):
        """Test comparison summary presentation."""
        # Capture console output
        console = Console(file=StringIO(), width=80)
        presenter = ResultsPresenter(console)
        
        # Should not raise any exceptions
        presenter.present_comparison_summary(
            tech_options=("React", "Vue"),
            num_constraints=3,
            winner="React",
            is_marginal=False
        )
        
        # Verify output was generated
        output = console.file.getvalue()
        assert len(output) > 0
        assert "React vs Vue" in output
        assert "React recommended" in output
    
    def test_present_comparison_summary_marginal(self):
        """Test comparison summary for marginal decision."""
        # Capture console output
        console = Console(file=StringIO(), width=80)
        presenter = ResultsPresenter(console)
        
        presenter.present_comparison_summary(
            tech_options=("React", "Vue"),
            num_constraints=2,
            winner="React",
            is_marginal=True
        )
        
        # Verify marginal decision formatting
        output = console.file.getvalue()
        assert "Close decision" in output
    
    def test_get_console(self):
        """Test console getter method."""
        console = Console()
        presenter = ResultsPresenter(console)
        assert presenter.get_console() is console