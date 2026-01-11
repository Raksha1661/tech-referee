"""
Core data models for The Referee technology comparison tool.

This module defines the fundamental data structures used throughout the application:
- Constraint: Represents evaluation criteria with importance weights
- Rating: Stores performance ratings for technology-constraint combinations
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Constraint:
    """
    Represents an evaluation criterion with importance weighting.
    
    Attributes:
        name: Human-readable name of the constraint (e.g., "Performance", "Budget")
        weight: Importance weight on 1-10 scale (10 = most important)
        normalized_weight: Weight normalized to 0-1 scale (calculated automatically)
        description: Optional detailed description of the constraint
    """
    name: str
    weight: int
    description: Optional[str] = None
    _normalized_weight: Optional[float] = None
    
    def __post_init__(self):
        """Validate constraint data after initialization."""
        self.validate_weight()
        self.validate_name()
    
    @property
    def normalized_weight(self) -> Optional[float]:
        """Get the normalized weight (0-1 scale)."""
        return self._normalized_weight
    
    @normalized_weight.setter
    def normalized_weight(self, value: float):
        """Set the normalized weight."""
        if value < 0 or value > 1:
            raise ValueError(f"Normalized weight must be between 0 and 1, got {value}")
        self._normalized_weight = value
    
    def validate_weight(self) -> None:
        """
        Validate that weight is within acceptable range (1-10).
        
        Raises:
            ValueError: If weight is not between 1 and 10 inclusive
        """
        if not isinstance(self.weight, int):
            raise ValueError(f"Weight must be an integer, got {type(self.weight).__name__}")
        
        if not (1 <= self.weight <= 10):
            raise ValueError(f"Weight must be between 1 and 10, got {self.weight}")
    
    def validate_name(self) -> None:
        """
        Validate that name is non-empty and meaningful.
        
        Raises:
            ValueError: If name is empty or only whitespace
        """
        if not isinstance(self.name, str):
            raise ValueError(f"Name must be a string, got {type(self.name).__name__}")
        
        if not self.name.strip():
            raise ValueError("Constraint name cannot be empty or only whitespace")


@dataclass
class Rating:
    """
    Stores a performance rating for a specific technology-constraint combination.
    
    Attributes:
        constraint_name: Name of the constraint being rated
        tech_option: Name of the technology option being rated
        rating: Performance rating on 1-10 scale (10 = best performance)
        weighted_score: Rating multiplied by constraint's normalized weight (calculated)
    """
    constraint_name: str
    tech_option: str
    rating: int
    weighted_score: Optional[float] = None
    
    def __post_init__(self):
        """Validate rating data after initialization."""
        self.validate_rating()
        self.validate_names()
    
    def validate_rating(self) -> None:
        """
        Validate that rating is within acceptable range (1-10).
        
        Raises:
            ValueError: If rating is not between 1 and 10 inclusive
        """
        if not isinstance(self.rating, int):
            raise ValueError(f"Rating must be an integer, got {type(self.rating).__name__}")
        
        if not (1 <= self.rating <= 10):
            raise ValueError(f"Rating must be between 1 and 10, got {self.rating}")
    
    def validate_names(self) -> None:
        """
        Validate that constraint_name and tech_option are non-empty.
        
        Raises:
            ValueError: If either name is empty or only whitespace
        """
        if not isinstance(self.constraint_name, str):
            raise ValueError(f"Constraint name must be a string, got {type(self.constraint_name).__name__}")
        
        if not isinstance(self.tech_option, str):
            raise ValueError(f"Tech option must be a string, got {type(self.tech_option).__name__}")
        
        if not self.constraint_name.strip():
            raise ValueError("Constraint name cannot be empty or only whitespace")
        
        if not self.tech_option.strip():
            raise ValueError("Tech option name cannot be empty or only whitespace")
    
    def calculate_weighted_score(self, normalized_weight: float) -> float:
        """
        Calculate and store the weighted score for this rating.
        
        Args:
            normalized_weight: The constraint's normalized weight (0-1 scale)
            
        Returns:
            The calculated weighted score (rating * normalized_weight)
        """
        if not (0 <= normalized_weight <= 1):
            raise ValueError(f"Normalized weight must be between 0 and 1, got {normalized_weight}")
        
        self.weighted_score = self.rating * normalized_weight
        return self.weighted_score