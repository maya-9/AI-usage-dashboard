# AI Usage Dashboard

An end-to-end data pipeline that downloads a Kaggle dataset on AI tool usage among students and professionals, cleans it, loads it into PostgreSQL, and displays it in an interactive Streamlit dashboard. The whole stack runs with Docker Compose.

## Note: 

Streamlit dashboard is still in progress. 


## Tech Stack

- **Python**: pandas, SQLAlchemy, psycopg2, kagglehub
- **PostgreSQL 18**: storage
- **Streamlit + Plotly**: dashboard
- **Docker Compose**: runs the database, the ETL job, and the app together

## Data Source

[AI Usage and Impact on Students and Professionals](https://www.kaggle.com/datasets/eishatuzzuhra/ai-usage-and-impact-on-students-and-professionals) on Kaggle. It's a public dataset, so no Kaggle account is needed.

## How It Works

```
Kaggle → ETL container (extract → transform → load) → PostgreSQL → Streamlit app
```

1. **Extract:** downloads the raw CSV from Kaggle into `data/`.
2. **Transform:** cleans and standardizes the data:
   - removes duplicate users by `User_ID`
   - standardizes inconsistent labels (gender, country, education level, AI tool names)
   - strips units and symbols (`"10 hrs"` → `10`, `"$20"` → `20`)
   - converts columns to proper numeric and categorical types
   - drops unused columns (`Tasks_Performed`, `Profession`)
   - saves the result to `data/clean.csv`
3. **Load:** creates the tables if they don't exist, then **upserts** the rows, so re-running the pipeline updates rows instead of duplicating them.
4. **Dashboard:** the Streamlit app queries Postgres directly, with sidebar filters.

## Database Schema

Three tables linked one-to-one by `user_id`:

| Table | Contents |
|---|---|
| `users` | Demographics: age, gender, country, user type, education level, monthly income |
| `ai_details` | AI usage: tool, purpose, hours per day, monthly cost |
| `results` | Outcomes: productivity, accuracy, satisfaction, time saved, work/study hours, would recommend |

`ai_details.user_id` and `results.user_id` are foreign keys to `users.user_id`.

## Dashboard Features

- **Filters:** user type, AI tool, productivity score range
- **KPIs:** user count, number of AI tools, % who would recommend AI
- **Charts:** users by AI tool
- [add any other charts here]

## Project Structure

```
ai-pipeline/
├── docker-compose.yml
├── .env.sample          # template for environment variables
├── etl/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── etl.py           # extract, transform, load
├── app/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app.py           # Streamlit dashboard
└── data/                # created at runtime (git-ignored)
```

## Getting Started

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), installed and running

### Setup

1. Clone the repo:
   ```
   git clone https://github.com/maya-9/AI-usage-dashboard.git
   cd AI-usage-dashboard
   ```
2. Create your `.env` from the template and set a password:
   ```
   cp .env.sample .env
   ```
   On Windows Command Prompt, use `copy .env.sample .env`.
3. Build and run everything:
   ```
   docker compose up --build
   ```
4. Open the dashboard at **http://localhost:8501**.

The ETL container runs once and exits when the load is done. The dashboard starts after the ETL finishes successfully.

### Useful Commands

| Command | Description |
|---|---|
| `docker compose up --build` | Rebuild and run everything |
| `docker compose down` | Stop everything (keeps data) |
| `docker compose down -v` | Stop and delete the database for a fresh start |
| `docker compose logs etl` | View ETL output |

### Connecting to the Database

From your machine (pgAdmin, notebooks), Postgres is at `localhost:5434`, using the credentials from `.env`. Port 5434 avoids clashing with a local Postgres install on 5432.

## Author
Maya Brumbalow | LinkedIN: https://www.linkedin.com/in/maya-brumbalow-b6a37229a/
