# 🏆 The Referee

A CLI tool for technology comparison using Multi-Criteria Decision Analysis (MCDA).

## 🎯 What is The Referee?

The Referee helps developers and technical decision-makers compare two technology options objectively using data-driven analysis. Instead of gut feelings, get mathematical recommendations based on your specific constraints and priorities.

## ✨ Features

- **Interactive CLI**: Beautiful, user-friendly command-line interface
- **MCDA Analysis**: Weighted Sum Model for objective technology comparison
- **Smart Recommendations**: Confidence levels and marginal decision detection
- **Rich Formatting**: Color-coded tables and professional output
- **Export Options**: Save results as JSON (data) and Markdown (reports)
- **Comprehensive Testing**: 125+ tests including property-based testing

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/tech-referee.git
cd tech-referee

# Install dependencies
pip install -e .
```

### Usage

```bash
# Run the interactive comparison tool
tech-referee

# Get help
tech-referee --help

# Run without export prompts
tech-referee --no-export

# Save exports to specific directory
tech-referee --output-dir ./reports
```

## 📊 Example Comparison

```
🏆 Welcome to The Referee! 🏆

Technology 1: React
Technology 2: Vue

Constraints:
• Budget (weight: 7)
• Performance (weight: 8) 
• Learning Curve (weight: 6)

[Interactive rating process...]

🎯 RECOMMENDATION: React
⚖️ Confidence: HIGH
📋 Analysis: React scores 7.8 vs Vue's 7.2 (8.3% advantage)
```

## 🛠️ Technology Stack

- **Python 3.8+**: Core language
- **Click**: CLI framework
- **Rich**: Beautiful terminal formatting
- **Hypothesis**: Property-based testing
- **Pytest**: Test framework

## 📁 Project Structure

```
tech-referee/
├── tech_referee/          # Main package
│   ├── cli.py            # CLI interface
│   ├── models.py         # Data models
│   ├── input_collector.py # User input handling
│   ├── scoring.py        # MCDA calculations
│   ├── presentation.py   # Results formatting
│   └── export.py         # File export functionality
├── tests/                # Comprehensive test suite
├── .kiro/specs/          # Requirements & design docs
└── pyproject.toml        # Project configuration
```

## 🧪 Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=tech_referee

# Run property-based tests only
pytest -k "properties"
```

## 📈 Use Cases

- **Framework Selection**: React vs Vue, Angular vs Svelte
- **Database Choice**: PostgreSQL vs MongoDB, MySQL vs SQLite  
- **Cloud Providers**: AWS vs Azure, GCP vs DigitalOcean
- **DevOps Tools**: Docker vs Podman, Jenkins vs GitHub Actions
- **Any Technology Decision**: Objective comparison of any two options

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- Built using spec-driven development methodology
- Comprehensive property-based testing with Hypothesis
- Beautiful CLI formatting with Rich
- Multi-Criteria Decision Analysis (MCDA) principles

---

**Made with ❤️ for better technology decisions**