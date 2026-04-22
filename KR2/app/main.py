import uuid
import time
from datetime import datetime
from typing import Optional, List
from fastapi import FastAPI, HTTPException, Response, Cookie, Depends
from itsdangerous import BadSignature

from .models import UserCreate, CommonHeaders
from .utils import create_session_token, decode_session_token

app = FastAPI(title="Control Work 2 - FastAPI")

# 3.2
sample_products = [
    {"product_id": 123, "name": "Smartphone", "category": "Electronics", "price": 599.99},
    {"product_id": 456, "name": "Phone Case", "category": "Accessories", "price": 19.99},
    {"product_id": 789, "name": "Iphone", "category": "Electronics", "price": 1299.99},
    {"product_id": 101, "name": "Headphones", "category": "Accessories", "price": 99.99},
    {"product_id": 202, "name": "Smartwatch", "category": "Electronics", "price": 299.99},
]

# 3.1
@app.post("/create_user")
async def create_user(user: UserCreate):
    return user

# 3.2
@app.get("/product/{product_id}")
async def get_product(product_id: int):
    product = next((p for p in sample_products if p["product_id"] == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product

@app.get("/products/search")
async def search_products(keyword: str, category: Optional[str] = None, limit: int = 10):
    results = [p for p in sample_products if keyword.lower() in p["name"].lower()]
    if category:
        results = [p for p in results if p["category"] == category]
    return results[:limit]

# 5.1 - 5.3
@app.post("/login")
async def login(response: Response):
    u_id = str(uuid.uuid4())
    token = create_session_token(u_id)
    response.set_cookie(key="session_token", value=token, httponly=True, max_age=300)
    return {"message": "Logged in", "user_id": u_id}

@app.get("/profile")
async def get_profile(response: Response, session_token: Optional[str] = Cookie(None)):
    if not session_token:
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        data = decode_session_token(session_token)
        user_id, last_act = data["user_id"], data["ts"]
    except BadSignature:
        raise HTTPException(status_code=401, detail="Invalid session")

    now = int(time.time())
    diff = now - last_act

    if diff >= 300:
        raise HTTPException(status_code=401, detail="Session expired")
    
    if 180 <= diff < 300:
        new_token = create_session_token(user_id)
        response.set_cookie(key="session_token", value=new_token, httponly=True, max_age=300)

    return {"user_id": user_id, "status": "Active session"}

# 5.4 - 5.5 
@app.get("/headers")
async def get_headers(headers: CommonHeaders = Depends()):
    return headers

@app.get("/info")
async def get_info(response: Response, headers: CommonHeaders = Depends()):
    response.headers["X-Server-Time"] = datetime.now().isoformat()
    return {
        "message": "Добро пожаловать! Ваши заголовки успешно обработаны.",
        "headers": headers
    }