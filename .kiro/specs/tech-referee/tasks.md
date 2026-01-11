# Implementation Plan: The Referee

## Overview

This implementation plan converts the MCDA-based technology comparison tool design into discrete coding tasks using Python. The approach prioritizes core functionality first, with comprehensive testing integrated throughout. The implementation uses Click for CLI framework, Rich for table formatting, and Hypothesis for property-based testing.

## Tasks

- [x] 1. Set up project structure and dependencies
  - Create Python package structure with proper __init__.py files
  - Set up pyproject.toml with dependencies: click, rich, hypothesis, pytest
  - Create entry point script for CLI command
  - _Requirements: 6.1, 6.5_

- [x] 2. Implement core data models
  - [x] 2.1 Create Constraint and Rating data classes
    - Define Constraint class with name, weight, and normalized_weight properties
    - Define Rating class for storing constraint-technology-rating combinations
    - Add validation methods for weight and rating ranges (1-10)
    - _Requirements: 2.2, 3.2_

  - [x]* 2.2 Write property test for constraint validation
    - **Property 2: Constraint Weight Validation**
    - **Validates: Requirements 2.2**

  - [x]* 2.3 Write property test for rating validation
    - **Property 4: Rating Range Validation**
    - **Validates: Requirements 3.2, 6.4**

- [x] 3. Implement input collection system
  - [x] 3.1 Create technology option input collector
    - Use Click prompts to collect two technology names
    - Implement validation to ensure options are different
    - Handle empty/whitespace inputs with error messages
    - _Requirements: 1.1, 1.2, 1.3, 1.4_

  - [x]* 3.2 Write property test for technology validation
    - **Property 1: Input Validation Consistency**
    - **Validates: Requirements 1.3**

  - [x] 3.3 Create constraint definition collector
    - Prompt for constraint names and importance weights
    - Support default constraints when none provided
    - Validate weight inputs and provide retry on invalid input
    - _Requirements: 2.1, 2.3, 2.4, 2.5_

  - [x] 3.4 Create rating collection system
    - Generate prompts for each constraint-technology combination
    - Validate rating inputs within 1-10 range
    - Store ratings in structured format for calculation
    - _Requirements: 3.1, 3.2_

  - [x]* 3.5 Write property test for rating collection completeness
    - **Property 3: Rating Collection Completeness**
    - **Validates: Requirements 3.1**

- [x] 4. Checkpoint - Ensure input collection tests pass
  - Ensure all tests pass, ask the user if questions arise.

- [x] 5. Implement MCDA scoring system
  - [x] 5.1 Create weighted sum model calculator
    - Implement weight normalization (sum to 1.0)
    - Calculate weighted scores for each technology option
    - Generate score breakdowns for analysis
    - _Requirements: 3.3, 3.4_

  - [x]* 5.2 Write property test for weighted score calculation
    - **Property 5: Weighted Score Calculation**
    - **Validates: Requirements 3.3, 3.4**

  - [x] 5.3 Implement recommendation engine
    - Identify higher-scoring technology option
    - Detect marginal decisions (≤5% difference)
    - Generate reasoning based on constraint performance
    - Identify top-performing constraints for each option
    - _Requirements: 5.1, 5.3, 5.4_

  - [x]* 5.4 Write property test for winner identification
    - **Property 7: Winner Identification**
    - **Validates: Requirements 5.1**

  - [x]* 5.5 Write property test for marginal decision detection
    - **Property 8: Marginal Decision Detection**
    - **Validates: Requirements 5.3**

  - [x]* 5.6 Write property test for strength analysis
    - **Property 9: Strength Analysis**
    - **Validates: Requirements 5.4**

- [x] 6. Implement results presentation
  - [x] 6.1 Create trade-off table formatter using Rich
    - Display constraints, weights, raw ratings, and weighted scores
    - Show total scores for both technology options
    - Use proper table formatting with clear alignment
    - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

  - [x]* 6.2 Write property test for table completeness
    - **Property 6: Trade-off Table Completeness**
    - **Validates: Requirements 4.1, 4.2, 4.3, 4.4**

  - [x] 6.3 Create recommendation presenter
    - Format recommendation with clear winner identification
    - Display reasoning and confidence level
    - Show strengths for each technology option
    - _Requirements: 5.2, 5.5_

- [x] 7. Implement export functionality
  - [x] 7.1 Create JSON export manager
    - Export complete comparison data including metadata
    - Generate descriptive filenames with timestamps
    - Provide confirmation messages with file paths
    - _Requirements: 7.1, 7.2, 7.4, 7.5_

  - [x] 7.2 Create Markdown export manager
    - Export formatted tables and recommendations
    - Use proper Markdown table syntax
    - Include metadata and timestamp information
    - _Requirements: 7.2, 7.3, 7.4_

  - [x]* 7.3 Write property test for export data integrity
    - **Property 10: Export Data Integrity**
    - **Validates: Requirements 7.2, 7.4**

- [x] 8. Integrate CLI interface and main workflow
  - [x] 8.1 Create main CLI command using Click
    - Implement help command with usage instructions
    - Orchestrate the complete comparison workflow
    - Handle errors gracefully with user-friendly messages
    - _Requirements: 6.1, 6.2, 6.4, 6.5_

  - [x] 8.2 Wire all components together
    - Connect input collection → scoring → recommendation → presentation
    - Implement optional export workflow
    - Add error handling and recovery mechanisms
    - _Requirements: 7.1, 7.5_

  - [x]* 8.3 Write integration tests
    - Test complete workflow from input to output
    - Test error handling and recovery paths
    - Test export functionality end-to-end
    - _Requirements: 6.4, 7.1_

- [x] 9. Final checkpoint - Ensure all tests pass
  - Ensure all tests pass, ask the user if questions arise.

## Notes

- Tasks marked with `*` are optional and can be skipped for faster MVP
- Each task references specific requirements for traceability
- Property tests validate universal correctness properties using Hypothesis
- Unit tests validate specific examples and edge cases using pytest
- Checkpoints ensure incremental validation throughout development
- The implementation prioritizes user experience with clear prompts and error handling