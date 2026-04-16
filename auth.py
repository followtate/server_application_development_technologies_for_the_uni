import secrets
import jwt
from datetime import datetime, timedelta
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials, OAuth2PasswordBearer
from passlib.context import CryptContext
from os import getenv
from dotenv import load_dotenv

load_dotenv()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_basic = HTTPBasic()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

SECRET_KEY = getenv("JWT_SECRET", "secret")
ALGORITHM = getenv("ALGORITHM", "HS256")

def verify_password(plain, hashed):
    return pwd_context.verify(plain, hashed)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def check_role(required_roles: list):
    def role_checker(username: str = Depends(get_current_user)):
        # В реальной БД здесь был бы запрос роли по username
        # Для примера: имитируем получение роли 'user'
        user_role = "user" 
        if user_role not in required_roles:
            raise HTTPException(status_code=403, detail="Not enough permissions")
        return username
    return role_checker