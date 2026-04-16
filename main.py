import os
import secrets
from fastapi import FastAPI, Depends, HTTPException, Request, Response
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from dotenv import load_dotenv

from database import init_db, get_db_connection
from models import UserCreate, Todo, TodoCreate
from auth import (
    pwd_context, security_basic, create_access_token, 
    get_password_hash, verify_password, check_role
)

load_dotenv()
init_db()

# Настройка лимитера (Задание 6.5)
limiter = Limiter(key_func=get_remote_address)
MODE = os.getenv("MODE", "DEV")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Защита документации (Задание 6.3)
@app.get("/docs", include_in_schema=False)
async def get_documentation(credentials: security_basic = Depends(security_basic)):
    if MODE == "PROD":
        raise HTTPException(status_code=404)
    
    correct_user = secrets.compare_digest(credentials.username, os.getenv("DOCS_USER", ""))
    correct_pass = secrets.compare_digest(credentials.password, os.getenv("DOCS_PASSWORD", ""))
    
    if not (correct_user and correct_pass):
        raise HTTPException(
            status_code=401, 
            detail="Unauthorized", 
            headers={"WWW-Authenticate": "Basic"}
        )
    return get_swagger_ui_html(openapi_url="/openapi.json", title="Docs")

@app.get("/openapi.json", include_in_schema=False)
async def openapi(credentials: security_basic = Depends(security_basic)):
    if MODE == "PROD": raise HTTPException(status_code=404)
    return get_openapi(title="FastAPI", version="1.0.0", routes=app.routes)

# Задания 6.2, 6.5, 8.1: Регистрация
@app.post("/register", status_code=201)
@limiter.limit("1/minute")
async def register(user: UserCreate, request: Request):
    conn = get_db_connection()
    try:
        hashed = get_password_hash(user.password)
        conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (user.username, hashed))
        conn.commit()
    except Exception:
        raise HTTPException(status_code=409, detail="User already exists")
    finally:
        conn.close()
    return {"message": "New user created"}

# Задания 6.4, 6.5: Логин
@app.post("/login")
@limiter.limit("5/minute")
async def login(user: UserCreate, request: Request):
    conn = get_db_connection()
    db_user = conn.execute("SELECT * FROM users WHERE username = ?", (user.username,)).fetchone()
    conn.close()
    
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    if not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Authorization failed")
    
    token = create_access_token({"sub": db_user["username"]})
    return {"access_token": token, "token_type": "bearer"}

# Задания 8.2: CRUD Todo
@app.post("/todos", response_model=Todo, status_code=201)
async def create_todo(todo: TodoCreate):
    conn = get_db_connection()
    cursor = conn.execute(
        "INSERT INTO todos (title, description) VALUES (?, ?)", 
        (todo.title, todo.description)
    )
    todo_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return {**todo.dict(), "id": todo_id, "completed": False}

@app.get("/todos/{todo_id}", response_model=Todo)
async def read_todo(todo_id: int):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,)).fetchone()
    conn.close()
    if not row: raise HTTPException(status_code=404)
    return dict(row)

@app.delete("/todos/{todo_id}")
async def delete_todo(todo_id: int):
    conn = get_db_connection()
    conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    conn.close()
    return {"message": "Deleted successfully"}

# Задание 7.1: RBAC
@app.get("/protected_resource")
async def protected_resource(username: str = Depends(check_role(["admin", "user"]))):
    return {"message": f"Access granted for {username}"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)