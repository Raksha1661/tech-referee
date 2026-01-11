"""
CLI interface for The Referee technology comparison tool.
"""

import click
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from .input_collector import InputCollector
from .scoring import WeightedSumCalculator, RecommendationEngine
from .presentation import ResultsPresenter
from .export import ExportManager


@click.command()
@click.version_option()
@click.option('--output-dir', '-o', default='.', help='Directory to save exported files')
@click.option('--no-export', is_flag=True, help='Skip export prompt and only display results')
def main(output_dir: str, no_export: bool):
    """
    The Referee - Compare two technology options using Multi-Criteria Decision Analysis.
    
    This tool helps you make informed technology decisions by evaluating options
    against your specific constraints and priorities.
    
    Examples:
        referee                    # Interactive comparison with export prompt
        referee --no-export        # Display results only, no export
        referee -o ./reports       # Save exports to ./reports directory
    """
    console = Console()
    
    try:
        # Display welcome message
        _display_welcome(console)
        
        # Collect input data
        console.print("\n🔍 [bold blue]Step 1: Data Collection[/bold blue]")
        input_collector = InputCollector()
        
        # Get technology options
        console.print("\n📋 Let's start by defining the two technology options to compare:")
        tech_options = input_collector.collect_tech_options()
        
        # Get constraints
        console.print(f"\n⚖️  Now let's define the evaluation constraints for comparing {tech_options[0]} vs {tech_options[1]}:")
        constraints = input_collector.collect_constraints()
        
        # Get ratings
        console.print(f"\n📊 Time to rate how each technology performs against each constraint:")
        ratings = input_collector.collect_ratings()
        
        # Calculate scores
        console.print("\n🧮 [bold blue]Step 2: Analysis[/bold blue]")
        console.print("Calculating weighted scores...")
        
        calculator = WeightedSumCalculator()
        calculator.set_constraints(constraints)
        calculator.set_ratings(ratings)
        score_breakdowns = calculator.calculate_weighted_scores()
        
        # Generate recommendation
        console.print("Generating recommendation...")
        engine = RecommendationEngine()
        results = engine.generate_recommendation(score_breakdowns, constraints)
        
        # Present results
        console.print("\n📈 [bold blue]Step 3: Results[/bold blue]")
        presenter = ResultsPresenter(console)
        presenter.present_complete_results(results, constraints)
        
        # Handle export
        if not no_export:
            console.print("\n💾 [bold blue]Step 4: Export (Optional)[/bold blue]")
            export_manager = ExportManager(output_dir)
            exported_files = export_manager.prompt_for_export(results, constraints)
            
            if exported_files:
                console.print("\n✅ [bold green]Comparison completed successfully![/bold green]")
                console.print("Results have been saved and are ready for sharing.")
            else:
                console.print("\n✅ [bold green]Comparison completed![/bold green]")
                console.print("Results displayed above. Use --output-dir to save files next time.")
        else:
            console.print("\n✅ [bold green]Comparison completed![/bold green]")
            console.print("Use 'referee --help' to see export options.")
            
    except KeyboardInterrupt:
        console.print("\n\n❌ [bold red]Operation cancelled by user.[/bold red]")
        console.print("Run 'referee' again to start a new comparison.")
        raise click.Abort()
    except Exception as e:
        console.print(f"\n\n❌ [bold red]An error occurred:[/bold red] {e}")
        console.print("Please try again or report this issue if it persists.")
        raise click.Abort()


def _display_welcome(console: Console):
    """Display welcome message and tool introduction."""
    welcome_text = Text()
    welcome_text.append("🏆 Welcome to ", style="bold")
    welcome_text.append("The Referee", style="bold blue")
    welcome_text.append("! 🏆", style="bold")
    
    description = """
A Multi-Criteria Decision Analysis (MCDA) tool for comparing technology options.

This tool will guide you through:
• Defining two technology options to compare
• Setting up evaluation constraints with importance weights  
• Rating each technology against each constraint
• Viewing detailed trade-off analysis
• Getting data-driven recommendations

Let's make your technology decision with confidence!
    """.strip()
    
    panel = Panel(
        description,
        title=welcome_text,
        border_style="blue",
        padding=(1, 2)
    )
    
    console.print(panel)


if __name__ == "__main__":
    main()