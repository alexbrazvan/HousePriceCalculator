from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse, JSONResponse
from pydantic import BaseModel
import pickle
import numpy as np
import pandas as pd
import os
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # în dev e ok așa
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="frontend"), name="static")

# Define the path to the users file
USERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users.json")

# 2. Ruta principală – trimite index.html
# 2. Ruta principală – trimite index.html
@app.get("/")
def home(request: Request):
    session = request.cookies.get("session")
    if session != "active":
        return RedirectResponse(url="/login")
    return FileResponse("frontend/index.html")

# 3. Ruta pentru pagina de login – trimite login.html
@app.get("/login")
def login_page():
    return FileResponse("frontend/login.html")

# 4. Ruta pentru pagina principală după login – trimite index.html
@app.get("/index")
def index_page(request: Request):
    # verificăm cookie-ul
    session = request.cookies.get("session")
    if session != "active":
        return RedirectResponse(url="/login")

    # dacă e logat → dă pagina index
    return FileResponse("frontend/index.html")

@app.get("/logout")
def logout():
    response = RedirectResponse(url="/login")
    response.delete_cookie("session")
    return response

@app.get("/register")
def register_page():
    return FileResponse("frontend/register.html")

@app.post("/register")
async def register_user(request: Request):
    data = await request.json()

    username = data["username"]
    password = data["password"]

    # Încarcă utilizatorii existenți
    with open(USERS_FILE, "r") as f:
        users = json.load(f)

    # Verifică dacă userul există deja
    for u in users["users"]:
        if u["username"] == username:
            return JSONResponse(
                {"success": False, "message": "Username already exists"},
                status_code=400
            )

    # Adaugă utilizator nou
    users["users"].append({"username": username, "password": password})

    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=4)

    return {"success": True}

@app.post("/login")
async def login(request: Request):
    data = await request.json()
    username = data["username"]
    password = data["password"]

    with open(USERS_FILE, "r") as f:
        users = json.load(f)

    for u in users["users"]:
        if u["username"] == username and u["password"] == password:
            response = JSONResponse({"success": True})
            response.set_cookie("session", "active")
            return response

    return JSONResponse({"success": False, "message": "Invalid username or password"}, status_code=400)

# încarcă modelul din fișierul care e lângă main.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "..", "model.pkl")  # urcă un nivel
MODEL_PATH = os.path.abspath(MODEL_PATH)

with open(MODEL_PATH, "rb") as f:
    model = pickle.load(f)

class HouseData(BaseModel):
    sqft: float
    bedrooms: int
    bathrooms: int

@app.post("/predict")
def predict_price(data: HouseData):
    input_data = pd.DataFrame([{
        'sqft': data.sqft,
        'bedrooms': data.bedrooms,
        'bathrooms': data.bathrooms
    }])
    prediction = model.predict(input_data)
    return {"predicted_price": float(prediction[0])}