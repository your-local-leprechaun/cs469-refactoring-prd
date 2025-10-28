# Subscription Budget Manager

**Smart budget tracking • Value-based recommendations • Subscription optimization**

---

## Overview

**Subscription Budget Manager** helps you optimize your streaming services, memberships, and recurring subscriptions by tracking costs and ranking them based on your personal value. Stop wasting money on services you barely use.

### The Problem
- Average person has 12+ subscriptions
- Many subscriptions go unused but continue charging monthly
- Hard to know which subscriptions give the best value
- Budgets are exceeded without awareness

### The Solution
Our intelligent algorithm calculates **value efficiency** (your rating / cost) to recommend which subscriptions to keep or cancel, ensuring you stay within budget while maximizing enjoyment.

---

## Features

### Core Features
- **Smart Recommendations** - Algorithm ranks subscriptions by value efficiency
- **Budget Tracking** - Set monthly limits and get instant feedback
- **Value Ratings** - Rate each service 1-10 based on your usage
- **Shared Plans** - Split costs with family/friends automatically
- **Annual Savings** - Discover which subscriptions save money as annual plans

### User Management
- Secure authentication with password hashing
- Personal accounts with isolated data
- Persistent storage across sessions

### Subscription Management
- Add, edit, and delete subscriptions
- Support for monthly and annual plans
- Track billing dates for each service
- Duplicate detection
- Real-time cost calculations

### Intelligent Features
- **Keep/Cancel Suggestions** - Automatically categorize based on budget
- **Efficiency Ranking** - See which subscriptions give best value
- **Cost Optimization** - Annual plan savings recommendations
- **Seasonal Adjustments** - Update values as usage changes

---

## Quick Start

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Installation

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd cs469-prd-implementation-Brayden-Luke

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python3 app.py
```

### First Run

1. Open browser to `http://localhost:5000`
2. Register a new account
3. Set your budget (e.g., $50/month)
4. Add subscriptions with costs and your personal value ratings
5. View recommendations on the dashboard

---

## How It Works

### The Algorithm

```
Value Efficiency = Your Rating (1-10) / Monthly Cost
```

**Example:**
- Netflix: $15.99/month, Rating: 8 → Efficiency: 0.50
- Spotify: $9.99/month, Rating: 9 → Efficiency: 0.90
- Disney+ (shared): $7.99/month, Rating: 6 → Efficiency: 0.75

**Result:** Spotify ranks highest

### Budget Recommendations

1. Sort subscriptions by efficiency (best value first)
2. Add up costs starting from highest efficiency
3. Keep subscriptions that fit within budget
4. Suggest canceling lower-efficiency subscriptions that exceed budget

---

## Project Structure

```
cs469-prd-implementation-Brayden-Luke/
├── Core Application
│   ├── app.py                  # Flask web server & routes
│   ├── database.py             # SQLite operations
│   └── recommendation.py       # Value efficiency algorithm
│
├── Frontend
│   ├── templates/              # HTML pages (9 files)
│   └── static/css/             # Styling
│
│
└── Configuration
    ├── requirements.txt        # Dependencies
    └── .gitignore             # Git ignore rules
```

---

## Technology Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.7+, Flask 3.0 |
| Database | SQLite3 |
| Authentication | Flask-Login, Werkzeug |
| Frontend | HTML5, CSS3, Jinja2 |
| Security | Password hashing, session management |


## Usage Examples

### Example 1: Budget Optimization

**Scenario:** $50/month budget, 5 subscriptions totaling $70/month

**Input:**
| Service | Cost | Your Rating | Efficiency |
|---------|------|-------------|------------|
| Spotify | $9.99 | 9 | 0.90 |
| Disney+ | $7.99 | 8 | 1.00 |
| Netflix | $15.99 | 7 | 0.44 |
| HBO Max | $15.99 | 6 | 0.38 |
| Hulu | $17.99 | 5 | 0.28 |

**Recommendation:**
- Keep: Disney+, Spotify, Netflix ($33.97)
- Cancel: HBO Max, Hulu (save $33.98/month)

### Example 2: Shared Plans

**Input:** Family Netflix plan $19.99, shared with 4 people

**Calculation:** $19.99 / 4 = $5.00 per person

**Result:** Much better efficiency with shared cost

---

## Security Features

- Password hashing (Werkzeug)
- Session management (Flask-Login)
- SQL injection prevention (parameterized queries)
- User data isolation
- Input validation
- Secure cookies (HTTPOnly, SameSite)

---

## Database Schema

### Users Table
- id (PRIMARY KEY)
- username (UNIQUE, NOT NULL)
- password_hash (NOT NULL)
- monthly_budget (DEFAULT 0.0)
- created_at (TIMESTAMP)

### Subscriptions Table
- id (PRIMARY KEY)
- user_id (FOREIGN KEY → users.id)
- name (NOT NULL)
- cost (NOT NULL)
- plan_type (monthly/annual)
- value_rating (1-10)
- rollover_date (1-31)
- shared_plan (BOOLEAN)
- shared_users (INTEGER)
- created_at (TIMESTAMP)
- updated_at (TIMESTAMP)

---

## Implementation Details

### Recommendation Algorithm

The core algorithm is implemented in `recommendation.py` with the following logic:

**Step 1: Calculate Monthly Cost**
```python
# Monthly plans - use cost as-is
monthly_cost = cost

# Annual plans - divide by 12
monthly_cost = cost / 12

# Shared plans - divide by number of users
monthly_cost = monthly_cost / shared_users
```

**Step 2: Calculate Efficiency**
```python
efficiency = value_rating / monthly_cost
```

**Step 3: Rank and Filter**
- Sort all subscriptions by efficiency (descending)
- Accumulate costs starting from highest efficiency
- Keep subscriptions within budget
- Mark remaining as "consider canceling"

### Key Files

**app.py** (404 lines)
- Flask application with routing and authentication
- 11 routes covering all user interactions
- Input validation and error handling
- Flash message feedback system

**database.py** (242 lines)
- SQLite database operations
- User authentication with password hashing
- Subscription CRUD operations
- Query optimization with indexes

**recommendation.py** (172 lines)
- Value efficiency calculations
- Subscription ranking algorithm
- Budget-based recommendations
- Annual savings suggestions

---

## Troubleshooting

### Port Already in Use
```bash
# Kill process on port 5000 (Linux/Mac)
lsof -ti:5000 | xargs kill -9
```

### Database Issues
```bash
# Reset database
rm subscriptions.db
python3 app.py
```

### Module Not Found
```bash
# Ensure virtual environment is activated
source venv/bin/activate
pip install -r requirements.txt
```


## Development

### Running the Application
```bash
python3 app.py
# Access at http://localhost:5000
```

### Database Management
The SQLite database (`subscriptions.db`) is created automatically on first run.

To reset:
```bash
rm subscriptions.db
python3 app.py  # Will recreate database
```

---

## Authors

**CS469 Project Team**
Implementation by: Brayden
Designed by: Luke

---
