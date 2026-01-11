# Design Document: The Referee

## Overview

The Referee is a command-line tool that implements a Multi-Criteria Decision Analysis (MCDA) system specifically designed for technology selection. The tool uses a weighted sum model (WSM) approach to evaluate two technology options against user-defined constraints, providing both detailed trade-off analysis and actionable recommendations.

The system follows a structured workflow: input collection → evaluation → analysis → recommendation → optional export. This design prioritizes user experience through clear prompts, validation, and formatted output while maintaining the mathematical rigor needed for objective technology comparisons.

## Architecture

The application follows a modular architecture with clear separation of concerns:

```mermaid
graph TD
    A[CLI Interface] --> B[Input Collector]
    A --> C[Results Presenter]
    B --> D[Validation Engine]
    D --> E[Scoring System]
    E --> F[MCDA Calculator]
    F --> G[Recommendation Engine]
    G --> C
    C --> H[Export Manager]
    
    subgraph "Data Layer"
        I[Comparison Model]
        J[Constraint Model]
        K[Results Model]
    end
    
    B --> I
    E --> J
    G --> K
```

**Core Components:**
- **CLI Interface**: Entry point handling command parsing and user interaction flow
- **Input Collector**: Manages interactive prompts and input validation
- **Scoring System**: Implements weighted sum model calculations
- **Recommendation Engine**: Analyzes scores and generates recommendations with reasoning
- **Results Presenter**: Formats and displays trade-off tables and recommendations
- **Export Manager**: Handles file output in multiple formats

## Components and Interfaces

### CLI Interface
**Technology Choice**: Node.js with Commander.js for command structure and Inquirer.js for interactive prompts
- **Responsibilities**: Command parsing, user flow orchestration, error handling
- **Key Methods**: 
  - `startComparison()`: Initiates the comparison workflow
  - `displayHelp()`: Shows usage instructions and examples
  - `handleErrors()`: Provides user-friendly error messages

### Input Collector
**Implementation**: Uses Inquirer.js prompt types (input, number, confirm)
- **Responsibilities**: Gathering technology options, constraints, and ratings
- **Validation Rules**:
  - Technology names must be non-empty and different
  - Constraint weights: 1-10 integer scale
  - Performance ratings: 1-10 integer scale
- **Key Methods**:
  - `collectTechOptions()`: Prompts for two technology names
  - `collectConstraints()`: Gathers constraint definitions and weights
  - `collectRatings()`: Collects performance ratings for each tech-constraint pair

### Scoring System (MCDA Implementation)
**Algorithm**: Weighted Sum Model (WSM) - chosen for simplicity and interpretability
- **Formula**: `Score = Σ(weight_i × rating_i)` for each technology option
- **Normalization**: Weights normalized to sum to 1.0 for consistent scoring
- **Key Methods**:
  - `calculateWeightedScores()`: Computes final scores for both options
  - `normalizeWeights()`: Ensures weights sum to 1.0
  - `generateScoreBreakdown()`: Provides detailed scoring analysis

### Recommendation Engine
**Logic**: Score-based recommendation with contextual reasoning
- **Decision Rules**:
  - Clear winner: >5% score difference
  - Marginal decision: ≤5% score difference (flag as close call)
  - Tie-breaking: Highlight top-performing constraints for each option
- **Key Methods**:
  - `generateRecommendation()`: Creates final recommendation with reasoning
  - `identifyStrengths()`: Finds top constraints for each technology
  - `assessConfidence()`: Determines recommendation confidence level

### Results Presenter
**Implementation**: CLI-table3 for formatted table output
- **Trade-off Table Format**:
  ```
  ┌─────────────────┬──────────┬──────────┬─────────────┬─────────────┐
  │ Constraint      │ Weight   │ React    │ Vue         │ Weighted    │
  │                 │          │ (Raw)    │ (Raw)       │ Scores      │
  ├─────────────────┼──────────┼──────────┼─────────────┼─────────────┤
  │ Learning Curve  │ 8 (0.32) │ 6        │ 8           │ 1.92 vs 2.56│
  │ Performance     │ 9 (0.36) │ 8        │ 7           │ 2.88 vs 2.52│
  │ Community       │ 8 (0.32) │ 9        │ 6           │ 2.88 vs 1.92│
  ├─────────────────┼──────────┼──────────┼─────────────┼─────────────┤
  │ TOTAL SCORE     │          │          │             │ 7.68 vs 7.00│
  └─────────────────┴──────────┴──────────┴─────────────┴─────────────┘
  ```

### Export Manager
**Supported Formats**: JSON (structured data) and Markdown (human-readable)
- **File Naming**: `tech-comparison-{timestamp}.{format}`
- **JSON Structure**: Complete comparison data including metadata
- **Markdown Format**: Formatted tables and recommendations for documentation

## Data Models

### Comparison Model
```typescript
interface Comparison {
  id: string;
  timestamp: Date;
  techOptions: [string, string];
  constraints: Constraint[];
  ratings: Rating[][];
  results: ComparisonResults;
}
```

### Constraint Model
```typescript
interface Constraint {
  name: string;
  weight: number;           // 1-10 scale
  normalizedWeight: number; // 0-1 scale (weight/sum of all weights)
  description?: string;
}
```

### Rating Model
```typescript
interface Rating {
  constraintName: string;
  techOption: string;
  rating: number;          // 1-10 scale
  weightedScore: number;   // rating × normalizedWeight
}
```

### Results Model
```typescript
interface ComparisonResults {
  scores: {
    [techOption: string]: {
      totalScore: number;
      breakdown: { constraint: string; weightedScore: number }[];
    }
  };
  recommendation: {
    winner: string;
    confidence: 'high' | 'medium' | 'low';
    reasoning: string;
    strengths: { [techOption: string]: string[] };
  };
}
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system—essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Property 1: Input Validation Consistency
*For any* pair of technology option names, if they are identical, the validation system should reject them and request different options
**Validates: Requirements 1.3**

### Property 2: Constraint Weight Validation
*For any* constraint entry, when a user provides a weight, the system should only accept values within the 1-10 range and reject all others
**Validates: Requirements 2.2**

### Property 3: Rating Collection Completeness
*For any* set of constraints and technology options, the system should prompt for ratings covering every constraint-technology combination
**Validates: Requirements 3.1**

### Property 4: Rating Range Validation
*For any* performance rating input, the system should only accept values within the 1-10 range and provide appropriate error messages for invalid inputs
**Validates: Requirements 3.2, 6.4**

### Property 5: Weighted Score Calculation
*For any* set of constraints with weights and ratings, the calculated weighted scores should equal the sum of (rating × normalized_weight) for each constraint
**Validates: Requirements 3.3, 3.4**

### Property 6: Trade-off Table Completeness
*For any* completed evaluation, the trade-off table should display all constraint names, all raw ratings, all weighted scores, and correct totals for both technology options
**Validates: Requirements 4.1, 4.2, 4.3, 4.4**

### Property 7: Winner Identification
*For any* two technology options with different total scores, the recommendation engine should correctly identify the higher-scoring option as the winner
**Validates: Requirements 5.1**

### Property 8: Marginal Decision Detection
*For any* two technology options where the score difference is within 5% of the higher score, the system should flag the decision as marginal
**Validates: Requirements 5.3**

### Property 9: Strength Analysis
*For any* completed evaluation, the system should correctly identify the top-performing constraints for each technology option based on weighted scores
**Validates: Requirements 5.4**

### Property 10: Export Data Integrity
*For any* comparison results, the exported data (JSON or markdown) should contain all original inputs, calculated scores, and recommendations with proper filename formatting including timestamps
**Validates: Requirements 7.2, 7.4**

## Error Handling

The system implements comprehensive error handling across all user interaction points:

### Input Validation Errors
- **Invalid Technology Names**: Empty strings, whitespace-only inputs, or identical options
- **Invalid Weights/Ratings**: Non-numeric inputs, values outside 1-10 range, decimal inputs where integers expected
- **Missing Required Data**: Incomplete constraint definitions, missing ratings

### System Errors
- **File System Errors**: Permission issues during export, disk space limitations
- **Calculation Errors**: Division by zero in normalization (handled by requiring at least one constraint)
- **Memory Constraints**: Large datasets exceeding available memory

### Error Recovery Strategies
- **Graceful Degradation**: Continue operation with default values when appropriate
- **User Guidance**: Clear error messages with specific correction instructions
- **Retry Mechanisms**: Allow users to re-enter invalid data without restarting
- **Validation Feedback**: Real-time validation with immediate feedback

## Testing Strategy

The testing approach combines unit testing for specific scenarios with property-based testing for comprehensive validation across all possible inputs.

### Unit Testing Focus
- **Specific Examples**: Test known scenarios with expected outcomes
- **Edge Cases**: Empty inputs, boundary values (1, 10), single constraint scenarios
- **Error Conditions**: Invalid inputs, file system failures, malformed data
- **Integration Points**: CLI prompt sequences, file export workflows

### Property-Based Testing Configuration
- **Framework**: fast-check for JavaScript/Node.js property-based testing
- **Test Iterations**: Minimum 100 iterations per property test
- **Input Generation**: Smart generators for constraints (1-10 range), technology names (non-empty strings), ratings matrices
- **Property Validation**: Each correctness property implemented as a separate property-based test

### Test Coverage Requirements
- **Core Logic**: 100% coverage of scoring calculations, validation rules, recommendation algorithms
- **CLI Interactions**: Verification of prompt sequences, input handling, output formatting
- **File Operations**: Export functionality, filename generation, data integrity
- **Error Paths**: All error conditions and recovery mechanisms

### Property Test Annotations
Each property-based test must include a comment linking to its design document property:
```javascript
// Feature: tech-referee, Property 5: Weighted Score Calculation
```

This dual testing approach ensures both correctness across all possible inputs (property tests) and proper handling of specific important scenarios (unit tests).