import pandas as pd
import plotly.express as px
import streamlit as st
import os
from sqlalchemy import create_engine, text


# 1. SET UP ----------------------------------------------------------------------------
# db config
DB_NAME = os.environ["DB_NAME"]
DB_USER = os.environ["DB_USER"]
DB_PASSWORD = os.environ["DB_PASSWORD"]
DB_HOST = os.environ["DB_HOST"]
DB_PORT = os.environ["DB_PORT"]

# page config
st.set_page_config(page_title="AI Usage", layout="wide")

# title
st.title("AI Usage Analysis")

#cache
@st.cache_resource
def get_engine():
    return create_engine(
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

# run queries 
@st.cache_data(ttl=600)
def q(sql, params=None):
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)

    
# 1: SIDEBAR ----------------------------------------------------------------------------
st.sidebar.header("Filters")

all_user_types = q("SELECT DISTINCT user_type FROM users WHERE user_type IS NOT NULL ORDER BY user_type")["user_type"].tolist()
all_tools = q("SELECT DISTINCT ai_tool FROM ai_details WHERE ai_tool IS NOT NULL ORDER BY ai_tool")['ai_tool'].tolist()
prod_min, prod_max = q("SELECT MIN(productivity_score), MAX(productivity_score) FROM results").iloc[0].astype(float)

chosen_user_types = st.sidebar.multiselect("User Types", all_user_types, default = all_user_types)
chosen_tools = st.sidebar.multiselect("AI Tools", all_tools, default = all_tools)
chosen_prod_score = st.sidebar.slider("Productivity Score", prod_min, prod_max, (prod_min, prod_max))

if not chosen_user_types: 
    st.warning("Pick at least one user type on the sidebar.")
    st.stop()

if not chosen_tools: 
    st.warning("Pick at least one AI Tool on the sidebar.")
    st.stop()

params = {
    "types": chosen_user_types,
    "tools": chosen_tools,
    "prod_min": chosen_prod_score[0],
    "prod_max": chosen_prod_score[1],
    "all_tools": len(chosen_tools) == len(all_tools),
    "full_prod": chosen_prod_score == (prod_min, prod_max),
}

FILTER_SQL = """
    FROM users        u
    JOIN ai_details   d ON u.user_id = d.user_id
    JOIN results      r ON u.user_id = r.user_id
    WHERE u.user_type = ANY(:types)
      AND (d.ai_tool = ANY(:tools)
           OR (d.ai_tool IS NULL AND :all_tools))
      AND (r.productivity_score BETWEEN :prod_min AND :prod_max
           OR (r.productivity_score IS NULL AND :full_prod))
"""


# 2: Summary row ----------------------------------------------------------------------------
# data for summary row
summary = q("""
    SELECT COUNT(*) AS user_count,
        COUNT(DISTINCT d.ai_tool) as tool_count,
        ROUND(100.0 * AVG((r.would_recommend = 'Yes')::int), 1) AS pct
    """ + FILTER_SQL, params)
row = summary.iloc[0]

# creating summary row
c1, c2, c3 = st.columns(3)
c1.metric("Headcount", f"{int(row['user_count']):,}")
c2.metric("Tool Count", int(row["tool_count"]))
c3.metric("Recommended", f"{float(row['pct']):.1f}%" if pd.notna(row["pct"]) else "—")


# 3: User count of each tool ----------------------------------------------------------------------------

tool_pop = q("""
    SELECT COALESCE(d.ai_tool, 'Unknown') AS ai_tool, COUNT(*) AS tools""" + 
    FILTER_SQL + """ GROUP BY 1 ORDER BY tools DESC""", params)

# making bar chart 
st.subheader("AI Tool User Population")
if tool_pop.empty:
    st.info("No users match these filters.")
else:
    fig = px.bar(tool_pop, x="tools", y="ai_tool", orientation="h",
                 title="Users by AI Tool",
                 labels={"tools": "User Count", "ai_tool": "AI Tool"})
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, width="stretch")


# 4: Accuracy Rating and Productivity score ------------------------------------------------------------

# break into two halves
left, right = st.columns(2)

accuracy_rating_by_tool = q(
    """SELECT COALESCE(d.ai_tool, 'Unknown') as ai_tool, """ 
    """ROUND(AVG(r.accuracy_rating)::numeric ,2) as rating""" +
    FILTER_SQL + """ GROUP BY 1 ORDER BY rating DESC""", params
)

# convert to numeric ratings
accuracy_rating_by_tool["rating"] = accuracy_rating_by_tool["rating"].astype(float)

# make a bar chart
with left: 
    st.subheader("Accuracy Rating")
    if accuracy_rating_by_tool.empty:
        st.info("No tools match these filters.")  
    else: 
        fig = px.bar(accuracy_rating_by_tool, x = "ai_tool", y = "rating",
                     title = "Accuracy Rating by AI Tool",
                     labels= {"ai_tool" : "AI tool", "rating": "Rating"})
        fig.update_layout(yaxis_range=[0, 5])
        st.plotly_chart(fig, width="stretch")
        
productivity_score_by_tool = q(
    """SELECT COALESCE(d.ai_tool, 'Unknown') as ai_tool, """ 
    """ROUND(AVG(r.productivity_score)::numeric ,2) as score""" +
    FILTER_SQL + """ GROUP BY 1 ORDER BY score DESC""", params
)

# convert to numeric score
productivity_score_by_tool["score"] = productivity_score_by_tool["score"].astype(float)

# make a bar chart
with right: 
    st.subheader("Productivity Score")
    if productivity_score_by_tool.empty:
        st.info("No tools match these filters.")  
    else: 
        fig = px.bar(productivity_score_by_tool, x = "ai_tool", y = "score",
                     title = "Productivity Score by AI Tool",
                     labels= {"ai_tool" : "AI tool", "score": "Score"})
        fig.update_layout(yaxis_range=[0, 10])
        st.plotly_chart(fig, width="stretch")
        

