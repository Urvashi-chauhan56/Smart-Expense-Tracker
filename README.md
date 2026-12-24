# Smart Expense Tracker 💰

A local-first Python personal finance management application with both a Command-Line Interface (CLI) and a Streamlit web dashboard.

## Features
- Add, view, update, and delete daily expenses (with confirmation)
- Categorize spending (Food, Travel, Shopping, Education, Entertainment, Healthcare, Other)
- Monthly budget tracking with automatic alerts (**On Track** < 80%, **Warning** 80%–100%, **Exceeded** > 100%)
- Search and filter by ID, date, category, payment method, or keyword
- Monthly summaries and category-wise spending breakdown
- Safe local CSV persistence with `Decimal` currency precision

## Tech Stack
- **Python 3.10+** (OOP, CSV, Datetime, Decimal)
- **Streamlit** & **Pandas** (Web UI)

## How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Web App (Streamlit)
```bash
streamlit run streamlit_app.py
```

### 3. Run the CLI Version
```bash
python main.py
```

## Project Structure
- `main.py` — CLI entry point
- `streamlit_app.py` — Streamlit web dashboard
- `models/` — `Expense` and `MonthlyBudget` classes
- `services/` — Business logic (`ExpenseManager`, `BudgetService`)
- `repositories/` — Atomic CSV read/write handlers
- `utils/` — Validators, formatters, and custom exceptions
