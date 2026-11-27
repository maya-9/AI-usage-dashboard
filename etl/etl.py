import kagglehub
import os 
from dotenv import load_dotenv
import pandas as pd
import numpy as np
from pathlib import Path
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
import time
load_dotenv()


# files
PROJECT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", PROJECT_DIR / "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)

# db variables
DB_USER = os.getenv("DB_USER", "postgres")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "ai_usage")

# 1. EXTRACT --------------------------------------------------------------------
# access kaggle 
path = kagglehub.dataset_download(
    "eishatuzzuhra/ai-usage-and-impact-on-students-and-professionals",
    output_dir=str(DATA_DIR)
)

# read in csv
csv_file = os.path.join(path, "AI_Usage_and_Impact_on_Students_and_Professionals.csv")
df = pd.read_csv(csv_file)
print(f"Raw file read in from Kaggle to {DATA_DIR}")


# 2. TRANSFORM --------------------------------------------------------------------
# drop duplicates
df = df.drop_duplicates(subset="User_ID")

# normalize NaN values
df = df.replace({np.nan: pd.NA})

# drop columns not needed
df = df.drop(columns=['Tasks_Performed'])
df = df.drop(columns=['Profession'])
     
# age
# remove "yrs"
df["Age"] = df["Age"].str.extract(r"(\d+)", expand=False)

# gender 
# Male, male, M, MALE,      -> "male"
# Female, F, FEMALE, female -> "female"
df["Gender"] = df["Gender"].str.strip().str.lower()
df["Gender"] = df["Gender"].replace({
    "male": "Male", "m": "Male",
    "female": "Female", "f": "Female",
    "other": "Other", "non-binary": "Other"
})

# country 
df["Country"] = df["Country"].str.strip().str.lower()
df["Country"] = df["Country"].replace({
    "u.k.": "united kingdom", 
    "united states of america": "united states"
}).str.title()

# education level 
# Bachelor's, BA/BSc, Bachelors, bachelor's degree  -> Bachelor's
# Undergraduate, undergrad                          -> Undergraduate
# Master's, Masters, MA/MSc, master's degree        -> Master's
# High School, Diploma, high school, HS             -> High School
# PhD, Ph.D.                                        -> PhD
df["Education_Level"] = df["Education_Level"].str.strip().str.lower()
df["Education_Level"] = df["Education_Level"].replace({
    "ba/bsc": "bachelor's", "bachelors": "bachelor's", "bachelor's degree": "bachelor's",
    "undergrad": "undergraduate",
    "masters": "master's", "ma/msc": "master's", "master's degree": "master's",
    "diploma": "high school", "hs": "high school",
    "ph.d.": "phd"
}).str.title()
df["Education_Level"] = df["Education_Level"].replace({"Phd":"PhD", "Bachelor'S": "Bachelor's", "Master'S": "Master's"})

# montly income 
# remove "$"
df["Monthly_Income"] = df["Monthly_Income"].str.extract(r"(\d+)", expand=False)

# ai tool 
# ChatGPT, chatgpt, Chat GPT, Chatgpt   -> ChatGPT
# Google Gemini, Gemini, gemeni         -> Google Gemini
# Microsoft Copilot, Copilot, copilot   -> Microsoft Copilot
# Claude, claude                        -> Claude
df["AI_Tool"] = df["AI_Tool"].str.strip()
df["AI_Tool"] = df["AI_Tool"].replace({
    "chatgpt": "ChatGPT", "chatgpt": "ChatGPT", "Chat GPT": "ChatGPT", "Chatgpt": "ChatGPT",
    "Gemini" : "Google Gemini", "gemini": "Google Gemini",
    "claude" : "Claude",
    "copilot": "Microsoft Copilot", "Copilot": "Microsoft Copilot"
})

# ai hours 
# remove "hrs"
df["AI_Usage_Hours_Per_Day"] = df["AI_Usage_Hours_Per_Day"].str.extract(r"(\d+\.?\d*)", expand=False)

# cost  
# remove dolar sign 
df["Monthly_AI_Cost"] = df["Monthly_AI_Cost"].str.extract(r"(\d+)", expand=False)

# time saved 
# remove "hrs"
df["Time_Saved_Hours_Per_Week"] = df["Time_Saved_Hours_Per_Week"].str.extract(r"(\d+)", expand=False)

# time working 
# remove "hrs"
df["Work_or_Study_Hours_Per_Day"] = df["Work_or_Study_Hours_Per_Day"].str.extract(r"(\d+)", expand=False)

# int8 
# age, income, accuracy, satisfaction, cost 
int_cols = ["Age", "Monthly_AI_Cost", "Accuracy_Rating", "Satisfaction_Score", 
            "Time_Saved_Hours_Per_Week", "Work_or_Study_Hours_Per_Day" ]
df[int_cols] = df[int_cols].astype("Int8")
df['Monthly_Income'] = df['Monthly_Income'].astype("Int64")

# category 
# gender, country, user type, education level, ai tool
cat_cols = ["Gender", "Country", "User_Type", "Education_Level", "AI_Tool", 
            "AI_Purpose", "Would_Recommend"]
df[cat_cols] = df[cat_cols].astype("category")

# float 
# ai hours, time saved, time working
float_cols = ["AI_Usage_Hours_Per_Day", "Productivity_Score"]
df[float_cols] = df[float_cols].apply(pd.to_numeric, errors="coerce").astype("Float32")

# make all columns lowercase for ease in loading
df.columns = df.columns.str.lower()

# save
clean = Path(DATA_DIR) / "clean.csv"
df.to_csv(clean, index=False)
print(f"Saved cleaned data to {clean}")

# reload
df = pd.read_csv(clean)


# 3. LOAD ------------------------------------------------------------------------------
# create engine
DB_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DB_URL)

# connect
for attempt in range(1, 6):
    try:
        with engine.connect():
            pass
        print("Connected!")
        break
    except OperationalError as e:
        if attempt == 5:
            raise SystemExit(f"Could not connect to Postgres at {DB_HOST}:{DB_PORT}: {e}")
        print(f"Postgres not ready (attempt {attempt}/5), retrying...")
        time.sleep(2)


# create tables
create_tables = """
CREATE TABLE IF NOT EXISTS users (
    user_id             TEXT PRIMARY KEY,
    age                 SMALLINT,
    gender              TEXT,
    country             TEXT,
    user_type           TEXT,
    education_level     TEXT,
    monthly_income      BIGINT
);
CREATE TABLE IF NOT EXISTS ai_details (
    user_id                 TEXT PRIMARY KEY REFERENCES users(user_id),
    ai_tool                 TEXT,
    ai_purpose              TEXT,
    ai_usage_hours_per_day  REAL,  
    monthly_ai_cost         SMALLINT
);
CREATE TABLE IF NOT EXISTS results (
    user_id                     TEXT PRIMARY KEY REFERENCES users(user_id),
    productivity_score          REAL,
    accuracy_rating             SMALLINT,
    satisfaction_score          SMALLINT,
    time_saved_hours_per_week   SMALLINT,
    work_or_study_hours_per_day SMALLINT,
    would_recommend             TEXT
);
"""
with engine.begin() as conn:
    conn.execute(text(create_tables))

# upsert function 
def upsert(df, table, key="user_id"):
    cols = list(df.columns)
    col_list = ", ".join(cols)
    placeholders = ", ".join(f":{c}" for c in cols)
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in cols if c != key)

    sql = text(f"""
        INSERT INTO {table} ({col_list})
        VALUES ({placeholders})
        ON CONFLICT ({key}) DO UPDATE SET {updates};
    """)

    rows = df.astype(object).where(df.notna(), None).to_dict(orient="records")
    with engine.begin() as conn:
        conn.execute(sql, rows)

# load rows
users_df = df[["user_id", "age", "gender", "country", "user_type",
               "education_level", "monthly_income"]]

ai_details_df = df[["user_id", "ai_tool", "ai_purpose", "ai_usage_hours_per_day",
                    "monthly_ai_cost"]]

results_df = df[["user_id","productivity_score", "accuracy_rating", "satisfaction_score",
                  "time_saved_hours_per_week", "work_or_study_hours_per_day", 
                  "would_recommend"]]

upsert(users_df, "users")
upsert(ai_details_df, "ai_details")
upsert(results_df, "results")

# report
print(f"Loaded {len(df)} rows into users, ai_details, results")
