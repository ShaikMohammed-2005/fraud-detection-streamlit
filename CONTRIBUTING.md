# Contributing to WorldOS

Thank you for your interest in contributing to WorldOS! This document provides guidelines and instructions for contributing.

## Code of Conduct

By participating in this project, you agree to abide by our Code of Conduct (see docs/contributor_agreement.md).

## How to Contribute

### Reporting Bugs

1. Check if the bug has already been reported in Issues
2. If not, create a new issue with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs actual behavior
   - Screenshots if applicable
   - Your environment (OS, browser, Python version)

### Suggesting Features

1. Check if the feature has been suggested
2. Create a new issue with:
   - Clear description of the feature
   - Use cases and benefits
   - Possible implementation approach
   - Any relevant examples

### Contributing Code

1. **Fork the repository**
2. **Create a branch**: `git checkout -b feature/your-feature-name`
3. **Make your changes**
4. **Write tests** for your changes
5. **Run tests**: `python -m pytest tests/`
6. **Commit**: `git commit -m "Add feature: description"`
7. **Push**: `git push origin feature/your-feature-name`
8. **Create Pull Request**

### Pull Request Guidelines

- Follow existing code style
- Write clear commit messages
- Include tests for new features
- Update documentation
- Keep PRs focused (one feature/fix per PR)
- Reference related issues

### Code Style

- Follow PEP 8 for Python code
- Use meaningful variable names
- Add comments for complex logic
- Keep functions small and focused
- Write docstrings for functions/classes

### Testing

- Write unit tests for new features
- Ensure all tests pass before submitting PR
- Aim for high test coverage
- Test edge cases

## Development Setup

```bash
# Clone repository
git clone https://github.com/worldos/worldos.git
cd worldos

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Initialize database
python -c "from app import init_db; init_db()"

# Run tests
python -m pytest tests/

# Run application
python app.py
```

## Project Structure

```
worldos/
├── app.py                  # Main application
├── schema.sql              # Database schema
├── services/               # Business logic
│   └── simple_script_runtime.py
├── templates/              # HTML templates
├── static/                 # CSS, JS, images
├── tests/                  # Test files
└── docs/                   # Documentation
```

## Areas for Contribution

### High Priority
- User authentication system
- Real-time notifications
- Mobile app (React Native)
- SimpleScript enhancements
- Security improvements

### Medium Priority
- Calendar integration
- Search functionality
- Dark mode
- Email integration
- File sharing

### Low Priority
- Themes
- Plugins
- Advanced analytics
- Social features

## Getting Help

- **Discord**: discord.gg/worldos
- **Email**: contributors@worldos.dev
- **Discussions**: GitHub Discussions

## Recognition

Contributors are recognized in:
- CONTRIBUTORS.md
- Release notes
- Project website
- Annual reports

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Questions?

Don't hesitate to ask! We're here to help.

---

**Thank you for contributing to WorldOS!**
