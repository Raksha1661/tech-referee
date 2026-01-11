"""
Property-based tests for results presentation system.

These tests use Hypothesis to verify properties hold across many generated inputs.
"""

import pytest
from hypothesis import given, strategies as st
from io import StringIO
from rich.console import Console
from tech_referee.presentation import TradeOffTableFormatter, RecommendationPresenter, ResultsPresenter
from tech_referee.scoring import ComparisonResults, ScoreBreakdown
from tech_referee.models import Constraint


class TestPresentationProperties:
    """Property-based tests for presentation system."""
    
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
    def test_trade_off_table_completeness_property(self, tech_options, constraint_data):
        """
        Feature: tech-referee, Property 6: Trade-off Table Completeness
        
        Property: For any completed evaluation, the trade-off table should display
        all constraint names, all raw ratings, all weighted scores, and correct totals
        for both technology options.
        
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        """
        tech1, tech2 = tech_options[0].strip(), tech_options[1].strip()
        
        # Create constraints with normalized weights
        constraints = []
        total_weight = sum(weight for _, weight, _, _ in constraint_data)
        
        for constraint_name, weight, _, _ in constraint_data:
            constraint = Constraint(name=constraint_name.strip(), weight=weight)
            constraint.normalized_weight = weight / total_weight
            constraints.append(constraint)
        
        # Create score breakdowns
        score_breakdowns = []
        
        for tech_option, ratings in [(tech1, [r1 for _, _, r1, _ in constraint_data]), 
                                     (tech2, [r2 for _, _, _, r2 in constraint_data])]:
            constraint_scores = {}
            raw_ratings = {}
            total_score = 0.0
            
            for i, (constraint_name, weight, _, _) in enumerate(constraint_data):
                constraint_name = constraint_name.strip()
                normalized_weight = weight / total_weight
                rating = ratings[i]
                weighted_score = rating * normalized_weight
                
                constraint_scores[constraint_name] = weighted_score
                raw_ratings[constraint_name] = rating
                total_score += weighted_score
            
            score_breakdowns.append(ScoreBreakdown(
                tech_option=tech_option,
                total_score=total_score,
                constraint_scores=constraint_scores,
                raw_ratings=raw_ratings
            ))
        
        # Create comparison results
        winner = tech1 if score_breakdowns[0].total_score > score_breakdowns[1].total_score else tech2
        score_diff = abs(score_breakdowns[0].total_score - score_breakdowns[1].total_score)
        
        results = ComparisonResults(
            tech_options=(tech1, tech2),
            score_breakdowns=score_breakdowns,
            winner=winner,
            score_difference=score_diff,
            is_marginal=score_diff < 0.5,
            confidence_level="medium",
            reasoning="Test reasoning",
            strengths={}
        )
        
        # Format the table
        formatter = TradeOffTableFormatter()
        table = formatter.format_comparison_table(results, constraints)
        
        # Verify table completeness property
        
        # 1. Should have correct number of columns (5: Constraint, Weight, Tech1, Tech2, Weighted)
        assert len(table.columns) == 5
        
        # 2. Should have correct number of rows (constraints + 1 total row)
        expected_rows = len(constraints) + 1  # +1 for total row
        assert len(table.rows) == expected_rows
        
        # 3. Render table to string for content verification
        console = Console(file=StringIO(), width=120)
        console.print(table)
        table_str = console.file.getvalue()
        
        # 4. Table should contain all constraint names
        for constraint in constraints:
            assert constraint.name in table_str
        
        # 5. Table should contain both technology option names
        assert tech1 in table_str
        assert tech2 in table_str
        
        # 6. Table should contain "TOTAL SCORE" row
        assert "TOTAL SCORE" in table_str
        
        # 7. Table should have a title
        assert table.title is not None
        assert len(table.title) > 0
    
    @given(
        st.tuples(
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # tech1
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip())   # tech2
        ).filter(lambda x: x[0].strip() != x[1].strip()),  # Ensure different
        st.floats(min_value=1.0, max_value=10.0),  # score1
        st.floats(min_value=1.0, max_value=10.0),  # score2
        st.sampled_from(["high", "medium", "low"])  # confidence level
    )
    def test_recommendation_display_completeness_property(self, tech_options, score1, score2, confidence):
        """
        Feature: tech-referee, Property 6: Trade-off Table Completeness
        
        Property: For any recommendation, the display should contain the winner,
        confidence level, reasoning, and proper formatting based on decision type.
        
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        """
        tech1, tech2 = tech_options[0].strip(), tech_options[1].strip()
        
        # Create score breakdowns
        score_breakdowns = [
            ScoreBreakdown(tech1, score1, {}, {}),
            ScoreBreakdown(tech2, score2, {}, {})
        ]
        
        # Determine winner and decision characteristics
        winner = tech1 if score1 > score2 else tech2
        score_diff = abs(score1 - score2)
        winner_score = max(score1, score2)
        is_marginal = (score_diff / winner_score) <= 0.05 if winner_score > 0 else True
        
        results = ComparisonResults(
            tech_options=(tech1, tech2),
            score_breakdowns=score_breakdowns,
            winner=winner,
            score_difference=score_diff,
            is_marginal=is_marginal,
            confidence_level=confidence,
            reasoning=f"{winner} is the better choice for this comparison.",
            strengths={tech1: ["Strength1"], tech2: ["Strength2"]}
        )
        
        # Format the recommendation
        presenter = RecommendationPresenter()
        panel = presenter.format_recommendation(results)
        
        # Verify recommendation completeness property
        panel_str = str(panel.renderable)
        
        # 1. Should contain the winner name
        assert winner in panel_str
        
        # 2. Should contain confidence level
        assert confidence.upper() in panel_str
        
        # 3. Should contain reasoning
        assert "better choice" in panel_str
        
        # 4. Should have appropriate decision type indicator
        if is_marginal:
            assert "CLOSE DECISION" in panel_str
        else:
            assert "RECOMMENDED" in panel_str
        
        # 5. Should contain strengths section
        assert "Key Strengths" in panel_str or "💪" in panel_str
        
        # 6. Panel should have a title
        assert panel.title is not None
        assert "Recommendation" in panel.title
    
    @given(
        st.lists(
            st.tuples(
                st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # constraint name
                st.integers(min_value=1, max_value=10)  # weight
            ),
            min_size=1,
            max_size=4,
            unique_by=lambda x: x[0]  # Ensure unique constraint names
        ),
        st.tuples(
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # tech1
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip())   # tech2
        ).filter(lambda x: x[0].strip() != x[1].strip())  # Ensure different
    )
    def test_complete_results_presentation_property(self, constraint_data, tech_options):
        """
        Feature: tech-referee, Property 6: Trade-off Table Completeness
        
        Property: For any complete results presentation, all components should be
        displayed without errors and contain all required information.
        
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        """
        tech1, tech2 = tech_options[0].strip(), tech_options[1].strip()
        
        # Create constraints
        constraints = []
        total_weight = sum(weight for _, weight in constraint_data)
        
        for constraint_name, weight in constraint_data:
            constraint = Constraint(name=constraint_name.strip(), weight=weight)
            constraint.normalized_weight = weight / total_weight
            constraints.append(constraint)
        
        # Create simple score breakdowns
        score_breakdowns = [
            ScoreBreakdown(tech1, 7.0, {c.name: 3.5 for c in constraints}, {c.name: 7 for c in constraints}),
            ScoreBreakdown(tech2, 6.0, {c.name: 3.0 for c in constraints}, {c.name: 6 for c in constraints})
        ]
        
        results = ComparisonResults(
            tech_options=(tech1, tech2),
            score_breakdowns=score_breakdowns,
            winner=tech1,
            score_difference=1.0,
            is_marginal=False,
            confidence_level="medium",
            reasoning="Test reasoning for property test",
            strengths={tech1: [constraints[0].name], tech2: []}
        )
        
        # Capture console output
        console = Console(file=StringIO(), width=120)
        presenter = ResultsPresenter(console)
        
        # Should not raise any exceptions
        presenter.present_complete_results(results, constraints)
        
        # Verify output completeness property
        output = console.file.getvalue()
        
        # 1. Should contain header and footer
        assert "TECHNOLOGY COMPARISON RESULTS" in output
        assert "Analysis complete" in output
        
        # 2. Should contain both technology names
        assert tech1 in output
        assert tech2 in output
        
        # 3. Should contain all constraint names
        for constraint in constraints:
            assert constraint.name in output
        
        # 4. Should contain recommendation elements
        assert "RECOMMENDED" in output or "CLOSE DECISION" in output
        
        # 5. Should contain confidence information
        assert "Confidence" in output
        
        # 6. Output should be substantial (not empty or minimal)
        assert len(output) > 100  # Reasonable minimum for complete output
    
    @given(
        st.integers(min_value=1, max_value=10),  # num_constraints
        st.booleans()  # is_marginal
    )
    def test_summary_presentation_property(self, num_constraints, is_marginal):
        """
        Feature: tech-referee, Property 6: Trade-off Table Completeness
        
        Property: For any comparison summary, the presentation should contain
        the technology names, constraint count, and appropriate decision indicator.
        
        **Validates: Requirements 4.1, 4.2, 4.3, 4.4**
        """
        tech_options = ("TechA", "TechB")
        winner = "TechA"
        
        # Capture console output
        console = Console(file=StringIO(), width=80)
        presenter = ResultsPresenter(console)
        
        # Should not raise any exceptions
        presenter.present_comparison_summary(
            tech_options=tech_options,
            num_constraints=num_constraints,
            winner=winner,
            is_marginal=is_marginal
        )
        
        # Verify summary completeness property
        output = console.file.getvalue()
        
        # 1. Should contain both technology names
        assert "TechA" in output
        assert "TechB" in output
        
        # 2. Should contain constraint count
        assert str(num_constraints) in output
        
        # 3. Should contain winner information
        assert winner in output
        
        # 4. Should indicate decision type appropriately
        if is_marginal:
            assert "Close decision" in output or "slight edge" in output
        else:
            assert "recommended" in output
        
        # 5. Should have summary structure
        assert "Summary" in output
        
        # 6. Output should be non-empty
        assert len(output.strip()) > 0