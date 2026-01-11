"""
Property-based tests for export functionality.

These tests use Hypothesis to verify properties hold across many generated inputs.
"""

import pytest
import json
import tempfile
import os
from hypothesis import given, strategies as st
from tech_referee.export import JSONExportManager, MarkdownExportManager, ExportManager, _sanitize_filename
from tech_referee.scoring import ComparisonResults, ScoreBreakdown
from tech_referee.models import Constraint


class TestExportProperties:
    """Property-based tests for export system."""
    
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
        ),
        st.sampled_from(["high", "medium", "low"])  # confidence level
    )
    def test_export_data_integrity_property(self, tech_options, constraint_data, confidence):
        """
        Feature: tech-referee, Property 10: Export Data Integrity
        
        Property: For any comparison results, the exported data (JSON or markdown)
        should contain all original inputs, calculated scores, and recommendations
        with proper filename formatting including timestamps.
        
        **Validates: Requirements 7.2, 7.4**
        """
        tech1, tech2 = tech_options[0].strip(), tech_options[1].strip()
        
        with tempfile.TemporaryDirectory() as temp_dir:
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
                confidence_level=confidence,
                reasoning=f"{winner} is the better choice based on the analysis.",
                strengths={tech1: [constraints[0].name], tech2: []}
            )
            
            # Test JSON export data integrity
            json_exporter = JSONExportManager(temp_dir)
            json_filepath = json_exporter.export_comparison(results, constraints)
            
            # Verify JSON file properties
            assert os.path.exists(json_filepath)
            assert json_filepath.endswith('.json')
            # Check that sanitized tech names are in filename (original names may contain invalid chars)
            json_filename = os.path.basename(json_filepath)
            safe_tech1 = _sanitize_filename(tech1)
            safe_tech2 = _sanitize_filename(tech2)
            assert safe_tech1 in json_filename or safe_tech2 in json_filename
            
            # Verify JSON content integrity
            with open(json_filepath, 'r') as f:
                json_data = json.load(f)
            
            # 1. Should contain all original technology options
            assert json_data['comparison']['technology_options']['option_1'] == tech1
            assert json_data['comparison']['technology_options']['option_2'] == tech2
            
            # 2. Should contain all constraints with correct data
            assert len(json_data['comparison']['constraints']) == len(constraints)
            for i, constraint in enumerate(constraints):
                json_constraint = json_data['comparison']['constraints'][i]
                assert json_constraint['name'] == constraint.name
                assert json_constraint['weight'] == constraint.weight
                assert abs(json_constraint['normalized_weight'] - constraint.normalized_weight) < 0.0001
            
            # 3. Should contain all ratings
            expected_rating_count = len(constraints) * 2  # 2 techs per constraint
            assert len(json_data['comparison']['ratings']) == expected_rating_count
            
            # 4. Should contain calculated scores
            assert tech1 in json_data['comparison']['scores']
            assert tech2 in json_data['comparison']['scores']
            
            # 5. Should contain recommendation data
            assert json_data['results']['winner'] == winner
            assert json_data['results']['confidence_level'] == confidence
            assert json_data['results']['reasoning'] == results.reasoning
            
            # 6. Should have proper metadata with timestamp
            assert 'export_timestamp' in json_data['metadata']
            assert json_data['metadata']['tool_name'] == "The Referee"
            
            # Test Markdown export data integrity
            md_exporter = MarkdownExportManager(temp_dir)
            md_filepath = md_exporter.export_comparison(results, constraints)
            
            # Verify Markdown file properties
            assert os.path.exists(md_filepath)
            assert md_filepath.endswith('.md')
            # Check that sanitized tech names are in filename (original names may contain invalid chars)
            md_filename = os.path.basename(md_filepath)
            assert safe_tech1 in md_filename or safe_tech2 in md_filename
            
            # Verify Markdown content integrity
            with open(md_filepath, 'r') as f:
                md_content = f.read()
            
            # 1. Should contain technology names in title
            assert f"{tech1} vs {tech2}" in md_content or f"{tech2} vs {tech1}" in md_content
            
            # 2. Should contain winner information
            assert f"**Winner:** {winner}" in md_content
            
            # 3. Should contain confidence level
            assert f"**Confidence:** {confidence.title()}" in md_content
            
            # 4. Should contain reasoning
            assert results.reasoning in md_content
            
            # 5. Should contain all constraint names
            for constraint in constraints:
                assert constraint.name in md_content
            
            # 6. Should contain table structure
            assert "| Constraint |" in md_content
            assert "| **TOTAL SCORE** |" in md_content
    
    @given(
        st.lists(
            st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),
            min_size=1,
            max_size=5,
            unique=True
        )
    )
    def test_filename_formatting_property(self, tech_names):
        """
        Feature: tech-referee, Property 10: Export Data Integrity
        
        Property: For any technology names, exported filenames should be
        properly formatted with technology names and timestamps.
        
        **Validates: Requirements 7.2, 7.4**
        """
        if len(tech_names) < 2:
            tech_names = tech_names + ["DefaultTech"]
        
        tech1, tech2 = tech_names[0].strip(), tech_names[1].strip()
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create minimal test data
            constraints = [Constraint(name="Test", weight=5)]
            constraints[0].normalized_weight = 1.0
            
            score_breakdowns = [
                ScoreBreakdown(tech1, 5.0, {"Test": 5.0}, {"Test": 5}),
                ScoreBreakdown(tech2, 4.0, {"Test": 4.0}, {"Test": 4})
            ]
            
            results = ComparisonResults(
                tech_options=(tech1, tech2),
                score_breakdowns=score_breakdowns,
                winner=tech1,
                score_difference=1.0,
                is_marginal=False,
                confidence_level="medium",
                reasoning="Test reasoning",
                strengths={}
            )
            
            # Test JSON filename formatting
            json_exporter = JSONExportManager(temp_dir)
            json_filepath = json_exporter.export_comparison(results, constraints)
            json_filename = os.path.basename(json_filepath)
            
            # Verify JSON filename properties
            assert json_filename.startswith("tech-comparison_")
            assert json_filename.endswith(".json")
            # Check that sanitized tech names are in filename
            safe_tech1 = _sanitize_filename(tech1)
            safe_tech2 = _sanitize_filename(tech2)
            assert safe_tech1 in json_filename or safe_tech2 in json_filename
            assert "vs" in json_filename
            # Should contain timestamp (format: YYYYMMDD_HHMMSS)
            assert len(json_filename.split('_')) >= 3  # tech-comparison, techs, timestamp
            
            # Test Markdown filename formatting
            md_exporter = MarkdownExportManager(temp_dir)
            md_filepath = md_exporter.export_comparison(results, constraints)
            md_filename = os.path.basename(md_filepath)
            
            # Verify Markdown filename properties
            assert md_filename.startswith("tech-comparison_")
            assert md_filename.endswith(".md")
            # Check that sanitized tech names are in filename
            assert safe_tech1 in md_filename or safe_tech2 in md_filename
            assert "vs" in md_filename
            # Should contain timestamp
            assert len(md_filename.split('_')) >= 3
    
    @given(
        st.lists(
            st.tuples(
                st.text(min_size=1, alphabet=st.characters(min_codepoint=32, max_codepoint=126)).filter(lambda x: x.strip()),  # constraint name
                st.integers(min_value=1, max_value=10),  # weight
                st.integers(min_value=1, max_value=10),  # rating1
                st.integers(min_value=1, max_value=10)   # rating2
            ),
            min_size=1,
            max_size=4,
            unique_by=lambda x: x[0]  # Ensure unique constraint names
        )
    )
    def test_score_preservation_property(self, constraint_data):
        """
        Feature: tech-referee, Property 10: Export Data Integrity
        
        Property: For any set of constraints and ratings, the exported data
        should preserve all calculated scores with mathematical accuracy.
        
        **Validates: Requirements 7.2, 7.4**
        """
        tech1, tech2 = "TechA", "TechB"
        
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create constraints with normalized weights
            constraints = []
            total_weight = sum(weight for _, weight, _, _ in constraint_data)
            
            for constraint_name, weight, _, _ in constraint_data:
                constraint = Constraint(name=constraint_name.strip(), weight=weight)
                constraint.normalized_weight = weight / total_weight
                constraints.append(constraint)
            
            # Create score breakdowns with precise calculations
            original_scores = {}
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
                
                original_scores[tech_option] = {
                    'total': total_score,
                    'constraint_scores': constraint_scores.copy(),
                    'raw_ratings': raw_ratings.copy()
                }
                
                score_breakdowns.append(ScoreBreakdown(
                    tech_option=tech_option,
                    total_score=total_score,
                    constraint_scores=constraint_scores,
                    raw_ratings=raw_ratings
                ))
            
            # Create comparison results
            winner = tech1 if original_scores[tech1]['total'] > original_scores[tech2]['total'] else tech2
            score_diff = abs(original_scores[tech1]['total'] - original_scores[tech2]['total'])
            
            results = ComparisonResults(
                tech_options=(tech1, tech2),
                score_breakdowns=score_breakdowns,
                winner=winner,
                score_difference=score_diff,
                is_marginal=False,
                confidence_level="medium",
                reasoning="Test reasoning",
                strengths={}
            )
            
            # Export to JSON and verify score preservation
            json_exporter = JSONExportManager(temp_dir)
            json_filepath = json_exporter.export_comparison(results, constraints)
            
            with open(json_filepath, 'r') as f:
                json_data = json.load(f)
            
            # Verify all scores are preserved with accuracy
            for tech_option in [tech1, tech2]:
                exported_scores = json_data['comparison']['scores'][tech_option]
                original = original_scores[tech_option]
                
                # Verify total score preservation
                assert abs(exported_scores['total_score'] - original['total']) < 0.0001
                
                # Verify constraint score preservation
                for constraint_name in original['constraint_scores']:
                    exported_weighted = exported_scores['constraint_scores'][constraint_name]
                    original_weighted = original['constraint_scores'][constraint_name]
                    assert abs(exported_weighted - original_weighted) < 0.0001
                
                # Verify raw rating preservation
                for constraint_name in original['raw_ratings']:
                    exported_rating = exported_scores['raw_ratings'][constraint_name]
                    original_rating = original['raw_ratings'][constraint_name]
                    assert exported_rating == original_rating
    
    @given(
        st.lists(st.sampled_from(['json', 'markdown']), min_size=1, max_size=2, unique=True)
    )
    def test_multi_format_export_consistency_property(self, export_formats):
        """
        Feature: tech-referee, Property 10: Export Data Integrity
        
        Property: For any combination of export formats, all formats should
        contain consistent data representing the same comparison results.
        
        **Validates: Requirements 7.2, 7.4**
        """
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test data
            constraints = [
                Constraint(name="Performance", weight=8),
                Constraint(name="Budget", weight=6)
            ]
            constraints[0].normalized_weight = 8/14
            constraints[1].normalized_weight = 6/14
            
            score_breakdowns = [
                ScoreBreakdown("React", 7.0, {"Performance": 4.57, "Budget": 2.43}, {"Performance": 8, "Budget": 4}),
                ScoreBreakdown("Vue", 6.0, {"Performance": 3.43, "Budget": 2.57}, {"Performance": 6, "Budget": 6})
            ]
            
            results = ComparisonResults(
                tech_options=("React", "Vue"),
                score_breakdowns=score_breakdowns,
                winner="React",
                score_difference=1.0,
                is_marginal=False,
                confidence_level="high",
                reasoning="React is the better choice for this comparison.",
                strengths={"React": ["Performance"], "Vue": ["Budget"]}
            )
            
            # Export in specified formats
            manager = ExportManager(temp_dir)
            exported_files = manager.export_results(results, constraints, formats=export_formats)
            
            # Verify all requested formats were exported
            for format_name in export_formats:
                assert format_name in exported_files
                assert os.path.exists(exported_files[format_name])
            
            # If both formats were exported, verify consistency
            if 'json' in exported_files and 'markdown' in exported_files:
                # Load JSON data
                with open(exported_files['json'], 'r') as f:
                    json_data = json.load(f)
                
                # Load Markdown content
                with open(exported_files['markdown'], 'r') as f:
                    md_content = f.read()
                
                # Verify consistent winner
                json_winner = json_data['results']['winner']
                assert f"**Winner:** {json_winner}" in md_content
                
                # Verify consistent confidence
                json_confidence = json_data['results']['confidence_level']
                assert f"**Confidence:** {json_confidence.title()}" in md_content
                
                # Verify consistent technology options
                json_tech1 = json_data['comparison']['technology_options']['option_1']
                json_tech2 = json_data['comparison']['technology_options']['option_2']
                assert json_tech1 in md_content and json_tech2 in md_content
                
                # Verify consistent reasoning
                json_reasoning = json_data['results']['reasoning']
                assert json_reasoning in md_content