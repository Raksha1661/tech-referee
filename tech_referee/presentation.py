"""
Results presentation system for The Referee technology comparison tool.

This module handles the formatting and display of comparison results using Rich
for beautiful console output including trade-off tables and recommendations.
"""

from typing import List, Dict
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.columns import Columns
from rich import box
from tech_referee.scoring import ComparisonResults, ScoreBreakdown
from tech_referee.models import Constraint


class TradeOffTableFormatter:
    """
    Formats and displays trade-off tables using Rich library.
    
    Creates beautiful console tables showing constraints, weights, ratings,
    and weighted scores for technology comparison analysis.
    """
    
    def __init__(self, console: Console = None):
        """
        Initialize the table formatter.
        
        Args:
            console: Rich Console instance (creates new one if None)
        """
        self.console = console or Console()
    
    def format_comparison_table(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint]
    ) -> Table:
        """
        Create a formatted trade-off table for technology comparison.
        
        Args:
            results: ComparisonResults object with scoring data
            constraints: List of Constraint objects used in comparison
            
        Returns:
            Rich Table object ready for display
            
        Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5
        """
        # Create table with proper styling
        table = Table(
            title="🔍 Technology Comparison Analysis",
            box=box.ROUNDED,
            show_header=True,
            header_style="bold cyan",
            title_style="bold magenta"
        )
        
        # Add columns
        table.add_column("Constraint", style="bold white", min_width=15)
        table.add_column("Weight", justify="center", style="yellow", min_width=8)
        
        # Add columns for each technology option
        tech1, tech2 = results.tech_options
        table.add_column(f"{tech1}\n(Raw)", justify="center", style="green", min_width=8)
        table.add_column(f"{tech2}\n(Raw)", justify="center", style="blue", min_width=8)
        table.add_column("Weighted Scores", justify="center", style="bright_white", min_width=15)
        
        # Get score breakdowns
        breakdown1 = next(b for b in results.score_breakdowns if b.tech_option == tech1)
        breakdown2 = next(b for b in results.score_breakdowns if b.tech_option == tech2)
        
        # Add rows for each constraint
        for constraint in constraints:
            constraint_name = constraint.name
            
            # Format weight display
            weight_display = f"{constraint.weight} ({constraint.normalized_weight:.2f})"
            
            # Get raw ratings
            raw1 = breakdown1.raw_ratings.get(constraint_name, 0)
            raw2 = breakdown2.raw_ratings.get(constraint_name, 0)
            
            # Get weighted scores
            weighted1 = breakdown1.constraint_scores.get(constraint_name, 0.0)
            weighted2 = breakdown2.constraint_scores.get(constraint_name, 0.0)
            
            # Format weighted scores with winner highlighting
            if weighted1 > weighted2:
                weighted_display = f"[bold green]{weighted1:.2f}[/bold green] vs {weighted2:.2f}"
            elif weighted2 > weighted1:
                weighted_display = f"{weighted1:.2f} vs [bold blue]{weighted2:.2f}[/bold blue]"
            else:
                weighted_display = f"{weighted1:.2f} vs {weighted2:.2f}"
            
            # Add row to table
            table.add_row(
                constraint_name,
                weight_display,
                str(raw1),
                str(raw2),
                weighted_display
            )
        
        # Add separator
        table.add_section()
        
        # Add total scores row
        total1 = breakdown1.total_score
        total2 = breakdown2.total_score
        
        if total1 > total2:
            total_display = f"[bold green]{total1:.2f}[/bold green] vs {total2:.2f}"
        elif total2 > total1:
            total_display = f"{total1:.2f} vs [bold blue]{total2:.2f}[/bold blue]"
        else:
            total_display = f"{total1:.2f} vs {total2:.2f}"
        
        table.add_row(
            "[bold]TOTAL SCORE[/bold]",
            "",
            "",
            "",
            f"[bold]{total_display}[/bold]"
        )
        
        return table
    
    def display_comparison_table(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint]
    ) -> None:
        """
        Display the trade-off table to console.
        
        Args:
            results: ComparisonResults object with scoring data
            constraints: List of Constraint objects used in comparison
        """
        table = self.format_comparison_table(results, constraints)
        self.console.print()
        self.console.print(table)
        self.console.print()


class RecommendationPresenter:
    """
    Formats and displays recommendation results with reasoning.
    
    Creates beautiful console output for recommendations including
    winner identification, confidence levels, and detailed reasoning.
    """
    
    def __init__(self, console: Console = None):
        """
        Initialize the recommendation presenter.
        
        Args:
            console: Rich Console instance (creates new one if None)
        """
        self.console = console or Console()
    
    def format_recommendation(self, results: ComparisonResults) -> Panel:
        """
        Create a formatted recommendation panel.
        
        Args:
            results: ComparisonResults object with recommendation data
            
        Returns:
            Rich Panel object ready for display
            
        Validates: Requirements 5.2, 5.5
        """
        # Determine panel style based on confidence
        if results.confidence_level == "high":
            panel_style = "bold green"
            confidence_emoji = "🎯"
        elif results.confidence_level == "medium":
            panel_style = "bold yellow"
            confidence_emoji = "⚖️"
        else:
            panel_style = "bold red"
            confidence_emoji = "🤔"
        
        # Create recommendation text
        recommendation_text = Text()
        
        # Add winner announcement
        if results.is_marginal:
            recommendation_text.append("🤝 CLOSE DECISION\n\n", style="bold yellow")
        else:
            recommendation_text.append(f"🏆 RECOMMENDED: {results.winner}\n\n", style="bold green")
        
        # Add confidence indicator
        recommendation_text.append(
            f"{confidence_emoji} Confidence: {results.confidence_level.upper()}\n\n",
            style=panel_style
        )
        
        # Add reasoning
        recommendation_text.append("📋 Analysis:\n", style="bold white")
        recommendation_text.append(f"{results.reasoning}\n\n", style="white")
        
        # Add strengths analysis
        if results.strengths:
            recommendation_text.append("💪 Key Strengths:\n", style="bold white")
            
            for tech_option, strengths in results.strengths.items():
                if strengths:
                    strengths_text = ", ".join(strengths[:3])  # Show top 3
                    if tech_option == results.winner:
                        recommendation_text.append(f"• {tech_option}: {strengths_text}\n", style="bold green")
                    else:
                        recommendation_text.append(f"• {tech_option}: {strengths_text}\n", style="white")
        
        # Create panel
        panel = Panel(
            recommendation_text,
            title="🎯 Recommendation",
            border_style=panel_style,
            padding=(1, 2)
        )
        
        return panel
    
    def format_summary_stats(self, results: ComparisonResults) -> Table:
        """
        Create a summary statistics table.
        
        Args:
            results: ComparisonResults object with scoring data
            
        Returns:
            Rich Table object with summary statistics
        """
        table = Table(
            title="📊 Summary Statistics",
            box=box.SIMPLE,
            show_header=True,
            header_style="bold cyan"
        )
        
        table.add_column("Metric", style="bold white")
        table.add_column("Value", justify="center", style="yellow")
        
        # Add summary statistics
        winner_score = next(b.total_score for b in results.score_breakdowns if b.tech_option == results.winner)
        loser = results.tech_options[0] if results.tech_options[1] == results.winner else results.tech_options[1]
        loser_score = next(b.total_score for b in results.score_breakdowns if b.tech_option == loser)
        
        percentage_diff = ((winner_score - loser_score) / winner_score * 100) if winner_score > 0 else 0
        
        table.add_row("Winner", f"[bold green]{results.winner}[/bold green]")
        table.add_row("Score Difference", f"{results.score_difference:.2f}")
        table.add_row("Percentage Advantage", f"{percentage_diff:.1f}%")
        table.add_row("Decision Type", "Marginal" if results.is_marginal else "Clear")
        table.add_row("Confidence Level", results.confidence_level.title())
        
        return table
    
    def display_recommendation(self, results: ComparisonResults) -> None:
        """
        Display the complete recommendation to console.
        
        Args:
            results: ComparisonResults object with recommendation data
        """
        # Display recommendation panel
        recommendation_panel = self.format_recommendation(results)
        self.console.print()
        self.console.print(recommendation_panel)
        
        # Display summary statistics
        summary_table = self.format_summary_stats(results)
        self.console.print()
        self.console.print(summary_table)
        self.console.print()


class ResultsPresenter:
    """
    Main presenter class that coordinates all result display components.
    
    Combines trade-off tables and recommendations into a cohesive
    presentation of technology comparison results.
    """
    
    def __init__(self, console: Console = None):
        """
        Initialize the results presenter.
        
        Args:
            console: Rich Console instance (creates new one if None)
        """
        self.console = console or Console()
        self.table_formatter = TradeOffTableFormatter(self.console)
        self.recommendation_presenter = RecommendationPresenter(self.console)
    
    def present_complete_results(
        self, 
        results: ComparisonResults, 
        constraints: List[Constraint]
    ) -> None:
        """
        Present complete comparison results including table and recommendation.
        
        Args:
            results: ComparisonResults object with all comparison data
            constraints: List of Constraint objects used in comparison
            
        Validates: Requirements 4.1, 4.2, 4.3, 4.4, 4.5, 5.2, 5.5
        """
        # Display header
        self.console.print()
        self.console.print("=" * 80, style="bold cyan")
        self.console.print("🏆 TECHNOLOGY COMPARISON RESULTS", style="bold magenta", justify="center")
        self.console.print("=" * 80, style="bold cyan")
        
        # Display trade-off table
        self.table_formatter.display_comparison_table(results, constraints)
        
        # Display recommendation
        self.recommendation_presenter.display_recommendation(results)
        
        # Display footer
        self.console.print("=" * 80, style="bold cyan")
        self.console.print("✨ Analysis complete! Use these insights to make your technology decision.", 
                          style="italic bright_white", justify="center")
        self.console.print("=" * 80, style="bold cyan")
        self.console.print()
    
    def present_comparison_summary(
        self, 
        tech_options: tuple, 
        num_constraints: int, 
        winner: str,
        is_marginal: bool
    ) -> None:
        """
        Present a quick summary of the comparison setup and result.
        
        Args:
            tech_options: Tuple of technology option names
            num_constraints: Number of constraints evaluated
            winner: Name of the winning technology
            is_marginal: Whether the decision was marginal
        """
        summary_text = Text()
        summary_text.append("📋 Comparison Summary\n\n", style="bold cyan")
        summary_text.append(f"Technologies: {tech_options[0]} vs {tech_options[1]}\n", style="white")
        summary_text.append(f"Constraints Evaluated: {num_constraints}\n", style="white")
        
        if is_marginal:
            summary_text.append(f"Result: Close decision (slight edge to {winner})\n", style="yellow")
        else:
            summary_text.append(f"Result: {winner} recommended\n", style="green")
        
        panel = Panel(
            summary_text,
            title="📊 Quick Summary",
            border_style="cyan",
            padding=(1, 2)
        )
        
        self.console.print()
        self.console.print(panel)
    
    def get_console(self) -> Console:
        """
        Get the console instance for external use.
        
        Returns:
            Rich Console instance
        """
        return self.console