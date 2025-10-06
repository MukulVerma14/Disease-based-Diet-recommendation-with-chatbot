Diet Recommendation System
==========================

A comprehensive diet recommendation system that provides personalized meal suggestions based on user health conditions, nutritional requirements, and health monitoring data. The system uses rule-based algorithms to recommend meals that align with specific dietary needs for various health conditions like diabetes, hypertension, anemia, obesity, and cholesterol management.

## 🏗️ Architecture & Technologies

### Backend Technologies
- **FastAPI** - Modern, fast web framework for building APIs with automatic OpenAPI documentation
- **SQLAlchemy** - Python SQL toolkit and Object-Relational Mapping (ORM) library
- **SQLite** - Lightweight, serverless database for data persistence
- **Pydantic** - Data validation and settings management using Python type annotations
- **Uvicorn** - ASGI server for running FastAPI applications

### Data Processing & ML
- **Pandas** - Data manipulation and analysis library for CSV processing
- **NumPy** - Numerical computing library for data operations
- **Scikit-learn** - Machine learning library (available for future ML enhancements)
- **XGBoost** - Gradient boosting framework (available for advanced recommendations)

### Frontend
- **HTML5/CSS3/JavaScript** - Minimal static frontend for user interaction
- **Fetch API** - Modern JavaScript API for making HTTP requests

### Development Tools
- **Python 3.8+** - Core programming language
- **Virtual Environment** - Isolated Python environment for dependency management
- **CSV Data Import** - Custom script for loading meal datasets

## 🎯 Key Features

- **Personalized Recommendations**: Disease-specific meal suggestions based on nutritional requirements
- **Health Monitoring**: Track blood sugar, blood pressure, weight, and cholesterol levels
- **Rule-Based Filtering**: Smart filtering based on nutritional content (sugar, sodium, protein, etc.)
- **User Management**: Create and manage user profiles with health conditions
- **RESTful API**: Complete REST API with automatic documentation
- **Real-time Scheduling**: Intelligent scheduling for health report submissions
- **Scalable Architecture**: Clean MVC structure for easy maintenance and extension

## 🗄️ Database Schema

The system uses **SQLite** as the database with three main entities and their relationships:

### Database Tables

#### 1. **Users Table** (`users`)
Stores user profiles and health conditions:
- `id` (Primary Key) - Unique user identifier
- `name` (String, Required) - User's full name
- `email` (String, Optional) - User's email address (unique)
- `disease` (String, Required) - Health condition (diabetes, hypertension, etc.)
- `goal` (Text, Optional) - User's dietary goals
- `created_at` (DateTime) - Account creation timestamp

#### 2. **Meals Table** (`meals`)
Contains meal data with comprehensive nutritional information:
- `id` (Primary Key) - Unique meal identifier
- `name` (String, Required) - Meal/recipe name
- `description` (Text, Optional) - Detailed meal description
- **Nutritional Data** (all Float, Optional):
  - `calories` - Energy content per serving
  - `sugar` - Sugar content (important for diabetes)
  - `sodium` - Sodium content (important for hypertension)
  - `protein` - Protein content (important for anemia)
  - `fat` - Total fat content
  - `carbs` - Carbohydrate content
  - `fiber` - Dietary fiber content
  - `cholesterol` - Cholesterol content

#### 3. **Reports Table** (`reports`)
Tracks user health metrics and meal consumption:
- `id` (Primary Key) - Unique report identifier
- `user_id` (Foreign Key) - References users.id (CASCADE delete)
- `meal_id` (Foreign Key, Optional) - References meals.id (SET NULL on delete)
- **Health Metrics** (all Float, Optional):
  - `blood_sugar` - Blood glucose level
  - `systolic_bp` - Systolic blood pressure
  - `diastolic_bp` - Diastolic blood pressure
  - `weight` - User's weight
  - `cholesterol_level` - Blood cholesterol level
- `notes` (String, Optional) - Additional notes
- `created_at` (DateTime) - Report timestamp

### Database Relationships
- **One-to-Many**: User → Reports (one user can have multiple reports)
- **One-to-Many**: Meal → Reports (one meal can be referenced in multiple reports)
- **Many-to-One**: Report → User (each report belongs to one user)
- **Many-to-One**: Report → Meal (each report can reference one meal)

### Data Import
- **CSV Import**: The system includes a custom script (`scripts/load_csv.py`) to import meal data from CSV files
- **Flexible Mapping**: Supports various CSV column naming conventions
- **Data Validation**: Automatic type conversion and null handling
- **Large Dataset**: Currently loaded with 500,000+ meals from nutritional databases

Quickstart
----------

1) Create a virtual environment and install deps

```bash
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
```

2) Import meals from your CSV (adjust the path)

```bash
python scripts/load_csv.py diet_dataset.csv
```

3) Run the API

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

4) Open the UI

- Visit `http://localhost:8000/` for the minimal UI
- API docs at `http://localhost:8000/docs`

REST API Overview
-----------------

- POST `/api/users/` create user `{ name, email?, disease, goal? }`
- GET `/api/users/` list users
- GET `/api/users/{id}` get user

- POST `/api/meals/` create meal
- GET `/api/meals/` list meals
- GET `/api/meals/{id}` get meal

- POST `/api/reports/` create report `{ user_id, meal_id?, blood_sugar?, systolic_bp?, diastolic_bp?, weight?, cholesterol_level?, notes? }`
- GET `/api/reports/` list reports
- GET `/api/reports/user/{user_id}` list a user's reports

- GET `/api/recommendations/next/{user_id}` next meals for the user
- GET `/api/recommendations/schedule/{user_id}` when to submit next report (minutes)

Interactive Assistant and Meal Logs
-----------------------------------

- POST `/api/meallogs/` create meal log `{ user_id, meal_id?, portion_size?, notes? }`
- GET `/api/meallogs/` list meal logs
- GET `/api/meallogs/user/{user_id}` list a user's meal logs

- POST `/api/assistant/ask` `{ user_id }` → returns follow-up questions about target and meal intake
- POST `/api/assistant/feedback` `{ user_id, on_target?, adjust? }` → updates latest report's `on_target` and user `preferences` (e.g., `{ "w_sugar": 1.2 }`)

Personalization
---------------

- Each `User` has a `preferences` JSON. The recommender re-ranks meals using these nutrient weights and adapts with feedback.

Notes
-----

- The recommender is rule-based using nutrients and recent reports. You can extend `app/services/recommender.py` to call your trained models.
- Scheduling hints are in `app/utils/scheduling.py` and can be refined by disease.

