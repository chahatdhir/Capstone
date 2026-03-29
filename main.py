from fastapi import FastAPI, HTTPException, UploadFile, File, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List
import sqlite3
import pandas as pd
import io
import matplotlib.pyplot as plt
import tempfile
from sqlalchemy import text
from db_postgres import engine
from schema import MealLogCreate


import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
db_path = os.path.join(BASE_DIR, "GIindex.db")


app = FastAPI()


templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

def get_conn():
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/get_all_meals")
def get_all_meals():
    conn = get_conn()
    try:
        df = pd.read_sql_query("SELECT * FROM GIindex", conn)
        return df.to_dict(orient="records")
    finally:
        conn.close()

@app.get("/get_meal/{meal_name}")
def get_meal(meal_name: str):
    conn = get_conn()
    try:
        cur = conn.cursor()
        stmt = """
        SELECT * FROM GIindex
        WHERE lower(food_name) LIKE ?
        LIMIT 10
        """
        cur.execute(stmt, (f"%{meal_name.lower()}%",))
        rows = cur.fetchall()

        if rows:
            return [dict(row) for row in rows]

        raise HTTPException(status_code=404, detail="Meal not found")
    finally:
        conn.close()



@app.post("/upload_glucose_csv")
async def upload_glucose_csv(file: UploadFile = File(...)):
    content = await file.read()
    df = pd.read_csv(io.BytesIO(content))

    df.columns = [c.strip().lower() for c in df.columns]
    if "timestamp" not in df.columns or "glucose_level" not in df.columns:
        raise HTTPException(
            status_code=400,
            detail="CSV must contain timestamp and glucose_level"
        )

    conn = get_conn()
    try:
        df.to_sql("GlucoseData", conn, if_exists="replace", index=False)
    finally:
        conn.close()

    return {"message": f"{len(df)} glucose records uploaded"}

@app.get("/get_glucose_data")
def get_glucose_data():
    conn = get_conn()
    try:
        df = pd.read_sql_query("SELECT * FROM GlucoseData", conn)
        return df.to_dict(orient="records")
    except:
        raise HTTPException(status_code=404, detail="No glucose data found")
    finally:
        conn.close()

@app.get("/detect_spikes")
def detect_spikes(threshold: int = 30):
    conn = get_conn()
    try:
        df = pd.read_sql_query(
            "SELECT * FROM GlucoseData ORDER BY timestamp", conn
        )
        df["timestamp"] = pd.to_datetime(df["timestamp"])

        spikes = []
        for i in range(1, len(df)):
            diff = df.loc[i, "glucose_level"] - df.loc[i-1, "glucose_level"]
            if diff >= threshold:
                spikes.append({
                    "time": str(df.loc[i, "timestamp"]),
                    "level": int(df.loc[i, "glucose_level"]),
                    "increase": int(diff)
                })

        return {"spikes": spikes}
    finally:
        conn.close()

@app.get("/glucose_spike_graph")
def glucose_spike_graph(threshold: int = 30):
    conn = get_conn()
    try:
        df = pd.read_sql_query(
            "SELECT * FROM GlucoseData ORDER BY timestamp", conn
        )

        if df.empty:
            raise HTTPException(status_code=404, detail="No glucose data found")

        df["timestamp"] = pd.to_datetime(df["timestamp"])

        spike_idx = []
        for i in range(1, len(df)):
            if df.loc[i, "glucose_level"] - df.loc[i-1, "glucose_level"] >= threshold:
                spike_idx.append(i)

        plt.figure(figsize=(10, 5))
        plt.plot(df["timestamp"], df["glucose_level"], label="Glucose Level")

        if spike_idx:
            plt.scatter(
                df.loc[spike_idx, "timestamp"],
                df.loc[spike_idx, "glucose_level"],
                color="red",
                label="Spikes"
            )

        plt.xlabel("Time")
        plt.ylabel("Glucose Level (mg/dL)")
        plt.title("Glucose Spike Detection")
        plt.legend()
        plt.tight_layout()

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        plt.savefig(tmp.name)
        plt.close()

        return StreamingResponse(open(tmp.name, "rb"), media_type="image/png")
    finally:
        conn.close()

class MealLog(BaseModel):
    meals: List[str]

@app.post("/analyze_meals")
def analyze_meals(log: MealLog):
    conn = get_conn()
    try:
        if not log.meals:
            raise HTTPException(status_code=400, detail="No meals provided")

        placeholders = ",".join("?" * len(log.meals))
        query = f"""
        SELECT * FROM GIindex
        WHERE lower(food_name) IN ({placeholders})
        """

        df = pd.read_sql_query(
            query,
            conn,
            params=[m.lower() for m in log.meals]
        )

        if df.empty:
            raise HTTPException(status_code=404, detail="No matching meals found")

        df = df.sort_values("glycemic_index", ascending=False)

        return {
            "selected_meals": log.meals,
            "analysis": df.to_dict(orient="records")
        }
    finally:
        conn.close()

@app.post("/log_meal")
def log_meal(meal: MealLogCreate):
    if meal.meal_type not in ["breakfast", "lunch", "snack", "dinner"]:
        raise HTTPException(status_code=400, detail="Invalid meal type")

    conn = get_conn()
   
    try:
       df = pd.read_sql_query(
        """
        SELECT glycemic_index, glycemic_load
        FROM GIindex
        WHERE lower(food_name) LIKE ?
        LIMIT 1
        """,
        conn,
        params=(f"%{meal.food_name.lower()}%",)
    )


    finally:
        conn.close()

    if df.empty:
        gi = None
        gl = None
    else:
        gi = int(df.iloc[0]["glycemic_index"])
        gl = float(df.iloc[0]["glycemic_load"])

    query = text("""
        INSERT INTO meal_logs 
        (meal_type, food_name, serving_size, preparation, glycemic_index, glycemic_load)
        VALUES 
        (:meal_type, :food_name, :serving_size, :preparation, :glycemic_index, :glycemic_load)
    """)

    with engine.connect() as conn:
        conn.execute(
            query,
            {
                **meal.model_dump(),
                "glycemic_index": gi,
                "glycemic_load": gl
            }
        )
        conn.commit()

    return {
        "message": "Meal logged successfully",
        "glycemic_index": gi,
        "glycemic_load": gl
    }

@app.get("/recent_meals")
def recent_meals(limit: int = 5):
    query = text("""
        SELECT meal_type, food_name, serving_size, preparation, created_at
        FROM meal_logs
        ORDER BY created_at DESC
        LIMIT :limit
    """)

    with engine.connect() as conn:
        rows = conn.execute(query, {"limit": limit}).mappings().all()

    return rows

@app.get("/db_test")
def db_test():
    from sqlalchemy import text
    with engine.connect() as conn:
        result = conn.execute(text("SELECT 1")).fetchone()
    return {"db_status": "connected"}

@app.get("/meal_nutrition/{meal_name}")
def meal_nutrition(meal_name: str):
    conn = get_conn()
    try:
        df = pd.read_sql_query(
        """
        SELECT food_name, carbs, protein, fat, fiber, 
           glycemic_index, glycemic_load
           FROM GIindex
           WHERE lower(food_name) LIKE ?
        LIMIT 1
        """,
       conn,
       params=(f"%{meal_name.strip().lower()}%",)
)

           
    finally:
        conn.close()

    if df.empty:
        raise HTTPException(status_code=404, detail="Meal not found")

    row = df.iloc[0]

    gi_category = (
        "Low" if row.glycemic_index < 55
        else "Medium" if row.glycemic_index <= 69
        else "High"
    )

    return {
        "meal": row.food_name,
        "nutrition": {
            "carbs": row.carbs,
            "protein": row.protein,
            "fat": row.fat,
            "fiber": row.fiber,
        },
        "gi": row.glycemic_index,
        "gl": row.glycemic_load,
        "gi_category": gi_category
    }



@app.get("/debug_tables")
def debug_tables():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
        return cur.fetchall()
    finally:
        conn.close()

