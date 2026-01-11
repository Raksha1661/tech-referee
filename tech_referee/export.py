"""
Export functionality for The Referee technology comparison tool.

This module handles exporting comparison results to various formats including
JSON for structured data and Markdown for human-readable documentation.
"""

import json
import os
import re
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
import click
from tech_referee.scoring import ComparisonResults
from tech_referee.models import Constraint


def _sanitize_filename(text: str) -> str:
    """
    Sanitize text for use in filenames by removing/replacing invalid characters.
    
    Args:
        text: The text to sanitize
        
    Returns:
        Sanitized text safe for use in filenames
    """
    # Replace invalid filename characters with underscores
    # Invalid characters: < > : " | ? * / \
    sanitized = re.sub(r'[<>:"|?*/\\]', '_', text)
    
    # Remove leading/trailing whitespace and dots
    sanitized = sanitized.strip(' .')
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = "tech"
    
    # Limit length to avoid filesystem issues
    if len(sanitized) > 50:
        sanitized = sanitized[:50].rstrip('_')
    
    return sanitized


class JSONExportManager:
    """
    Manages export of comparison results to JSON format.
    
    Exports complete comparison data including metadata, constraints,
    ratings, scores, and recommendations in structured JSON format.
    """
    
    def __init__(self, output_dir: str = "."):
        """
        Initialize the JSON export manager.
        
        Args:
            output_dir: Directory to save exported files (default: current directory)
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def export_comparison(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Export comparison results to JSON file.
        
        Args:
            results: ComparisonResults object with all comparison data
            constraints: List of Constraint objects used in comparison
            metadata: Optional additional metadata to include
            
        Returns:
            Path to the exported JSON file
            
        Validates: Requirements 7.1, 7.2, 7.4, 7.5
        """
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        tech1, tech2 = results.tech_options
        safe_tech1 = _sanitize_filename(tech1)
        safe_tech2 = _sanitize_filename(tech2)
        filename = f"tech-comparison_{safe_tech1}-vs-{safe_tech2}_{timestamp}.json"
        filepath = self.output_dir / filename
        
        # Prepare export data
        export_data = self._prepare_export_data(results, constraints, metadata)
        
        # Write to JSON file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        return str(filepath)
    
    def _prepare_export_data(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint],
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Prepare structured data for JSON export.
        
        Args:
            results: ComparisonResults object
            constraints: List of Constraint objects
            metadata: Optional additional metadata
            
        Returns:
            Dictionary with structured export data
        """
        export_data = {
            "metadata": {
                "export_timestamp": datetime.now().isoformat(),
                "tool_name": "The Referee",
                "tool_version": "0.1.0",
                "comparison_type": "technology_comparison",
                **(metadata or {})
            },
            "comparison": {
                "technology_options": {
                    "option_1": results.tech_options[0],
                    "option_2": results.tech_options[1]
                },
                "constraints": [
                    {
                        "name": constraint.name,
                        "weight": constraint.weight,
                        "normalized_weight": constraint.normalized_weight,
                        "description": constraint.description
                    }
                    for constraint in constraints
                ],
                "ratings": self._extract_ratings_data(results),
                "scores": {
                    breakdown.tech_option: {
                        "total_score": breakdown.total_score,
                        "constraint_scores": breakdown.constraint_scores,
                        "raw_ratings": breakdown.raw_ratings
                    }
                    for breakdown in results.score_breakdowns
                }
            },
            "results": {
                "winner": results.winner,
                "score_difference": results.score_difference,
                "is_marginal_decision": results.is_marginal,
                "confidence_level": results.confidence_level,
                "reasoning": results.reasoning,
                "strengths": results.strengths
            },
            "summary": {
                "total_constraints": len(constraints),
                "winner_score": next(
                    b.total_score for b in results.score_breakdowns 
                    if b.tech_option == results.winner
                ),
                "loser_score": next(
                    b.total_score for b in results.score_breakdowns 
                    if b.tech_option != results.winner
                ),
                "percentage_advantage": self._calculate_percentage_advantage(results)
            }
        }
        
        return export_data
    
    def _extract_ratings_data(self, results: ComparisonResults) -> List[Dict[str, Any]]:
        """
        Extract ratings data from score breakdowns.
        
        Args:
            results: ComparisonResults object
            
        Returns:
            List of rating dictionaries
        """
        ratings = []
        
        for breakdown in results.score_breakdowns:
            for constraint_name, rating in breakdown.raw_ratings.items():
                ratings.append({
                    "constraint_name": constraint_name,
                    "technology_option": breakdown.tech_option,
                    "rating": rating,
                    "weighted_score": breakdown.constraint_scores.get(constraint_name, 0.0)
                })
        
        return ratings
    
    def _calculate_percentage_advantage(self, results: ComparisonResults) -> float:
        """
        Calculate percentage advantage of winner over loser.
        
        Args:
            results: ComparisonResults object
            
        Returns:
            Percentage advantage (0-100)
        """
        winner_score = next(
            b.total_score for b in results.score_breakdowns 
            if b.tech_option == results.winner
        )
        
        if winner_score == 0:
            return 0.0
        
        return (results.score_difference / winner_score) * 100


class MarkdownExportManager:
    """
    Manages export of comparison results to Markdown format.
    
    Exports formatted tables and recommendations in Markdown format
    suitable for documentation and sharing.
    """
    
    def __init__(self, output_dir: str = "."):
        """
        Initialize the Markdown export manager.
        
        Args:
            output_dir: Directory to save exported files (default: current directory)
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def export_comparison(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Export comparison results to Markdown file.
        
        Args:
            results: ComparisonResults object with all comparison data
            constraints: List of Constraint objects used in comparison
            metadata: Optional additional metadata to include
            
        Returns:
            Path to the exported Markdown file
            
        Validates: Requirements 7.2, 7.3, 7.4
        """
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        tech1, tech2 = results.tech_options
        safe_tech1 = _sanitize_filename(tech1)
        safe_tech2 = _sanitize_filename(tech2)
        filename = f"tech-comparison_{safe_tech1}-vs-{safe_tech2}_{timestamp}.md"
        filepath = self.output_dir / filename
        
        # Generate Markdown content
        markdown_content = self._generate_markdown_content(results, constraints, metadata)
        
        # Write to Markdown file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        return str(filepath)
    
    def _generate_markdown_content(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint],
        metadata: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate complete Markdown content for the comparison.
        
        Args:
            results: ComparisonResults object
            constraints: List of Constraint objects
            metadata: Optional additional metadata
            
        Returns:
            Complete Markdown content as string
        """
        tech1, tech2 = results.tech_options
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        content = []
        
        # Header
        content.append(f"# Technology Comparison: {tech1} vs {tech2}")
        content.append("")
        content.append(f"**Generated:** {timestamp}")
        content.append(f"**Tool:** The Referee v0.1.0")
        content.append("")
        
        # Metadata section
        if metadata:
            content.append("## Metadata")
            content.append("")
            for key, value in metadata.items():
                content.append(f"- **{key.replace('_', ' ').title()}:** {value}")
            content.append("")
        
        # Executive Summary
        content.append("## Executive Summary")
        content.append("")
        content.append(f"**Winner:** {results.winner}")
        content.append(f"**Confidence:** {results.confidence_level.title()}")
        content.append(f"**Decision Type:** {'Marginal' if results.is_marginal else 'Clear'}")
        content.append("")
        content.append(f"**Analysis:** {results.reasoning}")
        content.append("")
        
        # Comparison Table
        content.append("## Detailed Comparison")
        content.append("")
        content.extend(self._generate_comparison_table(results, constraints))
        content.append("")
        
        # Strengths Analysis
        if results.strengths:
            content.append("## Strengths Analysis")
            content.append("")
            for tech_option, strengths in results.strengths.items():
                if strengths:
                    content.append(f"### {tech_option}")
                    for strength in strengths:
                        content.append(f"- {strength}")
                    content.append("")
        
        # Summary Statistics
        content.append("## Summary Statistics")
        content.append("")
        winner_score = next(b.total_score for b in results.score_breakdowns if b.tech_option == results.winner)
        loser_score = next(b.total_score for b in results.score_breakdowns if b.tech_option != results.winner)
        percentage_advantage = ((winner_score - loser_score) / winner_score * 100) if winner_score > 0 else 0
        
        content.append(f"- **Total Constraints Evaluated:** {len(constraints)}")
        content.append(f"- **Winner Score:** {winner_score:.2f}")
        content.append(f"- **Runner-up Score:** {loser_score:.2f}")
        content.append(f"- **Score Difference:** {results.score_difference:.2f}")
        content.append(f"- **Percentage Advantage:** {percentage_advantage:.1f}%")
        content.append("")
        
        # Footer
        content.append("---")
        content.append("")
        content.append("*This comparison was generated using The Referee, a CLI tool for technology decision-making using Multi-Criteria Decision Analysis (MCDA).*")
        
        return "\n".join(content)
    
    def _generate_comparison_table(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint]
    ) -> List[str]:
        """
        Generate Markdown table for the comparison.
        
        Args:
            results: ComparisonResults object
            constraints: List of Constraint objects
            
        Returns:
            List of strings representing table rows
        """
        tech1, tech2 = results.tech_options
        breakdown1 = next(b for b in results.score_breakdowns if b.tech_option == tech1)
        breakdown2 = next(b for b in results.score_breakdowns if b.tech_option == tech2)
        
        table = []
        
        # Table header
        table.append(f"| Constraint | Weight | {tech1} (Raw) | {tech2} (Raw) | Weighted Scores |")
        table.append("|------------|--------|---------------|---------------|-----------------|")
        
        # Constraint rows
        for constraint in constraints:
            name = constraint.name
            weight_display = f"{constraint.weight} ({constraint.normalized_weight:.2f})"
            
            raw1 = breakdown1.raw_ratings.get(name, 0)
            raw2 = breakdown2.raw_ratings.get(name, 0)
            
            weighted1 = breakdown1.constraint_scores.get(name, 0.0)
            weighted2 = breakdown2.constraint_scores.get(name, 0.0)
            
            # Highlight winner in weighted scores
            if weighted1 > weighted2:
                weighted_display = f"**{weighted1:.2f}** vs {weighted2:.2f}"
            elif weighted2 > weighted1:
                weighted_display = f"{weighted1:.2f} vs **{weighted2:.2f}**"
            else:
                weighted_display = f"{weighted1:.2f} vs {weighted2:.2f}"
            
            table.append(f"| {name} | {weight_display} | {raw1} | {raw2} | {weighted_display} |")
        
        # Total row
        total1 = breakdown1.total_score
        total2 = breakdown2.total_score
        
        if total1 > total2:
            total_display = f"**{total1:.2f}** vs {total2:.2f}"
        elif total2 > total1:
            total_display = f"{total1:.2f} vs **{total2:.2f}**"
        else:
            total_display = f"{total1:.2f} vs {total2:.2f}"
        
        table.append(f"| **TOTAL SCORE** | | | | **{total_display}** |")
        
        return table


class ExportManager:
    """
    Main export manager that coordinates JSON and Markdown exports.
    
    Provides a unified interface for exporting comparison results
    in multiple formats with consistent file naming and metadata.
    """
    
    def __init__(self, output_dir: str = "."):
        """
        Initialize the export manager.
        
        Args:
            output_dir: Directory to save exported files (default: current directory)
        """
        self.output_dir = output_dir
        self.json_exporter = JSONExportManager(output_dir)
        self.markdown_exporter = MarkdownExportManager(output_dir)
    
    def export_results(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint],
        formats: List[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, str]:
        """
        Export comparison results in specified formats.
        
        Args:
            results: ComparisonResults object with all comparison data
            constraints: List of Constraint objects used in comparison
            formats: List of export formats ('json', 'markdown'). Default: both
            metadata: Optional additional metadata to include
            
        Returns:
            Dictionary mapping format names to exported file paths
            
        Validates: Requirements 7.1, 7.2, 7.4, 7.5
        """
        if formats is None:
            formats = ['json', 'markdown']
        
        exported_files = {}
        
        if 'json' in formats:
            json_path = self.json_exporter.export_comparison(results, constraints, metadata)
            exported_files['json'] = json_path
        
        if 'markdown' in formats:
            markdown_path = self.markdown_exporter.export_comparison(results, constraints, metadata)
            exported_files['markdown'] = markdown_path
        
        return exported_files
    
    def prompt_for_export(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint],
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, str]]:
        """
        Interactively prompt user for export preferences and export results.
        
        Args:
            results: ComparisonResults object with all comparison data
            constraints: List of Constraint objects used in comparison
            metadata: Optional additional metadata to include
            
        Returns:
            Dictionary mapping format names to exported file paths, or None if skipped
        """
        # Ask if user wants to export
        if not click.confirm("\n💾 Would you like to save these results to a file?"):
            return None
        
        # Ask for export formats
        export_json = click.confirm("Export as JSON (structured data)?", default=True)
        export_markdown = click.confirm("Export as Markdown (readable format)?", default=True)
        
        if not export_json and not export_markdown:
            click.echo("No export formats selected. Skipping export.")
            return None
        
        # Determine formats
        formats = []
        if export_json:
            formats.append('json')
        if export_markdown:
            formats.append('markdown')
        
        # Export files
        try:
            exported_files = self.export_results(results, constraints, formats, metadata)
            
            # Display confirmation
            click.echo("\n✅ Export successful!")
            for format_name, filepath in exported_files.items():
                click.echo(f"  📄 {format_name.upper()}: {filepath}")
            
            return exported_files
            
        except Exception as e:
            click.echo(f"\n❌ Export failed: {e}")
            return None