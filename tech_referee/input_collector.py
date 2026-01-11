"""
Input collection system for The Referee technology comparison tool.

This module handles interactive user input collection including:
- Technology option names
- Constraint definitions and weights
- Performance ratings for each technology-constraint combination
"""

from typing import List, Tuple, Dict
import click
from tech_referee.models import Constraint, Rating


class InputCollector:
    """
    Handles interactive collection of user input for technology comparison.
    
    This class provides methods to collect technology options, constraints,
    and ratings through Click's interactive prompt system.
    """
    
    def __init__(self):
        """Initialize the input collector."""
        self.tech_options: Tuple[str, str] = ("", "")
        self.constraints: List[Constraint] = []
        self.ratings: List[Rating] = []
    
    def collect_tech_options(self) -> Tuple[str, str]:
        """
        Collect two technology option names from the user.
        
        Ensures that:
        - Both options are non-empty and not just whitespace
        - The two options are different from each other
        - Provides clear error messages and retry on invalid input
        
        Returns:
            Tuple of two technology option names
            
        Validates: Requirements 1.1, 1.2, 1.3, 1.4
        """
        click.echo("\n🔍 Technology Comparison Setup")
        click.echo("=" * 40)
        click.echo("Let's compare two technology options!")
        
        while True:
            # Collect first technology option
            tech1 = click.prompt(
                "\nEnter the first technology option",
                type=str
            ).strip()
            
            if not tech1:
                click.echo("❌ Technology name cannot be empty. Please try again.")
                continue
            
            # Collect second technology option
            tech2 = click.prompt(
                "Enter the second technology option",
                type=str
            ).strip()
            
            if not tech2:
                click.echo("❌ Technology name cannot be empty. Please try again.")
                continue
            
            # Validate that options are different
            if tech1.lower() == tech2.lower():
                click.echo("❌ The two technology options must be different. Please try again.")
                continue
            
            # Success - store and return the options
            self.tech_options = (tech1, tech2)
            click.echo(f"\n✅ Comparing: {tech1} vs {tech2}")
            return self.tech_options
    
    def collect_constraints(self) -> List[Constraint]:
        """
        Collect constraint definitions and importance weights from the user.
        
        Features:
        - Prompts for constraint names and weights (1-10 scale)
        - Provides default constraints if none are provided
        - Validates weight inputs and provides retry on invalid input
        - Allows user to add multiple constraints
        
        Returns:
            List of Constraint objects with names and weights
            
        Validates: Requirements 2.1, 2.3, 2.4, 2.5
        """
        click.echo("\n📊 Constraint Definition")
        click.echo("=" * 40)
        click.echo("Define the criteria that matter for your decision.")
        click.echo("Each constraint will be weighted by importance (1-10 scale).")
        
        constraints = []
        
        # Ask if user wants to use default constraints
        use_defaults = click.confirm(
            "\nWould you like to use default constraints (Budget, Performance, Learning Curve)?",
            default=True
        )
        
        if use_defaults:
            default_constraints = [
                ("Budget", 7, "Cost considerations and financial impact"),
                ("Performance", 8, "Speed, efficiency, and scalability"),
                ("Learning Curve", 6, "Ease of adoption and team skill requirements")
            ]
            
            click.echo("\n📋 Default constraints:")
            for name, weight, desc in default_constraints:
                constraint = Constraint(name=name, weight=weight, description=desc)
                constraints.append(constraint)
                click.echo(f"  • {name} (weight: {weight}) - {desc}")
            
            # Ask if they want to modify weights
            modify_weights = click.confirm("\nWould you like to modify the default weights?")
            if modify_weights:
                for i, constraint in enumerate(constraints):
                    new_weight = self._prompt_for_weight(
                        f"Weight for '{constraint.name}' (current: {constraint.weight})",
                        default=constraint.weight
                    )
                    constraint.weight = new_weight
        else:
            click.echo("\n📝 Let's define your custom constraints:")
            
        # Allow adding additional constraints
        while True:
            if constraints:
                add_more = click.confirm("\nWould you like to add another constraint?")
                if not add_more:
                    break
            elif use_defaults:
                # If we used defaults, ask if they want to add more
                add_more = click.confirm("\nWould you like to add another constraint?")
                if not add_more:
                    break
            else:
                # If no defaults and no constraints yet, we need at least one
                click.echo("\n📝 Let's define your custom constraints:")
            
            # Get constraint name
            while True:
                name = click.prompt("Constraint name", type=str).strip()
                if name:
                    break
                click.echo("❌ Constraint name cannot be empty. Please try again.")
            
            # Get constraint weight
            weight = self._prompt_for_weight(f"Importance weight for '{name}' (1-10)")
            
            # Optional description
            description = click.prompt(
                "Description (optional)",
                type=str,
                default="",
                show_default=False
            ).strip()
            
            # Create and add constraint
            try:
                constraint = Constraint(
                    name=name,
                    weight=weight,
                    description=description if description else None
                )
                constraints.append(constraint)
                click.echo(f"✅ Added constraint: {name} (weight: {weight})")
            except ValueError as e:
                click.echo(f"❌ Error creating constraint: {e}")
                continue
            
            # If this was the first constraint and we didn't use defaults
            if len(constraints) == 1 and not use_defaults:
                click.echo("\n💡 Tip: Add at least 2-3 constraints for a meaningful comparison.")
                # Ask if they want to add more after the first one
                add_more = click.confirm("Would you like to add another constraint?")
                if not add_more:
                    break
        
        # Ensure we have at least one constraint
        if not constraints:
            click.echo("\n⚠️  No constraints defined. Using minimal default constraint.")
            constraints.append(Constraint(name="Overall Suitability", weight=5))
        
        self.constraints = constraints
        
        # Display summary
        click.echo(f"\n📋 Final constraints ({len(constraints)} total):")
        for constraint in constraints:
            desc = f" - {constraint.description}" if constraint.description else ""
            click.echo(f"  • {constraint.name} (weight: {constraint.weight}){desc}")
        
        return self.constraints
    
    def collect_ratings(self) -> List[Rating]:
        """
        Collect performance ratings for each constraint-technology combination.
        
        Features:
        - Generates prompts for each constraint-technology pair
        - Validates rating inputs within 1-10 range
        - Stores ratings in structured format for calculation
        - Provides clear context for each rating request
        
        Returns:
            List of Rating objects for all combinations
            
        Validates: Requirements 3.1, 3.2
        """
        if not self.tech_options[0] or not self.constraints:
            raise ValueError("Must collect tech options and constraints before ratings")
        
        click.echo("\n⭐ Performance Rating")
        click.echo("=" * 40)
        click.echo("Rate how well each technology performs for each constraint.")
        click.echo("Use a 1-10 scale where 10 = excellent, 1 = poor")
        
        ratings = []
        tech1, tech2 = self.tech_options
        
        for constraint in self.constraints:
            click.echo(f"\n📊 {constraint.name}")
            if constraint.description:
                click.echo(f"   {constraint.description}")
            click.echo(f"   Weight: {constraint.weight}/10")
            
            # Rating for first technology
            rating1 = self._prompt_for_rating(
                f"How well does {tech1} perform for {constraint.name}?"
            )
            
            # Rating for second technology  
            rating2 = self._prompt_for_rating(
                f"How well does {tech2} perform for {constraint.name}?"
            )
            
            # Create rating objects
            try:
                rating_obj1 = Rating(
                    constraint_name=constraint.name,
                    tech_option=tech1,
                    rating=rating1
                )
                rating_obj2 = Rating(
                    constraint_name=constraint.name,
                    tech_option=tech2,
                    rating=rating2
                )
                
                ratings.extend([rating_obj1, rating_obj2])
                
                # Show comparison
                click.echo(f"   {tech1}: {rating1}/10  |  {tech2}: {rating2}/10")
                
            except ValueError as e:
                click.echo(f"❌ Error creating rating: {e}")
                # This shouldn't happen with our validation, but just in case
                continue
        
        self.ratings = ratings
        
        # Display summary
        click.echo(f"\n✅ Collected {len(ratings)} ratings successfully!")
        return self.ratings
    
    def _prompt_for_weight(self, prompt_text: str, default: int = None) -> int:
        """
        Prompt for a weight value with validation.
        
        Args:
            prompt_text: The prompt message to display
            default: Optional default value
            
        Returns:
            Valid weight value (1-10)
        """
        while True:
            try:
                if default is not None:
                    weight = click.prompt(prompt_text, type=int, default=default)
                else:
                    weight = click.prompt(prompt_text, type=int)
                
                # Validate range
                if 1 <= weight <= 10:
                    return weight
                else:
                    click.echo("❌ Weight must be between 1 and 10. Please try again.")
                    
            except click.Abort:
                raise
            except (ValueError, TypeError):
                click.echo("❌ Please enter a valid number between 1 and 10.")
    
    def _prompt_for_rating(self, prompt_text: str) -> int:
        """
        Prompt for a rating value with validation.
        
        Args:
            prompt_text: The prompt message to display
            
        Returns:
            Valid rating value (1-10)
        """
        while True:
            try:
                rating = click.prompt(f"   {prompt_text} (1-10)", type=int)
                
                # Validate range
                if 1 <= rating <= 10:
                    return rating
                else:
                    click.echo("   ❌ Rating must be between 1 and 10. Please try again.")
                    
            except click.Abort:
                raise
            except (ValueError, TypeError):
                click.echo("   ❌ Please enter a valid number between 1 and 10.")
    
    def get_collected_data(self) -> Dict:
        """
        Get all collected data in a structured format.
        
        Returns:
            Dictionary containing tech_options, constraints, and ratings
        """
        return {
            "tech_options": self.tech_options,
            "constraints": self.constraints,
            "ratings": self.ratings
        }