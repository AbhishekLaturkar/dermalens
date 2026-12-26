import hashlib
import hmac
import secrets
import sqlite3
import time

from fastapi import APIRouter, Depends, Form, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import connect

router = APIRouter()
bearer = HTTPBearer()

def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 600_000)

def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()

def new_session(con, user_id):
    token = secrets.token_urlsafe(32)
    con.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                (token_hash(token), user_id, time.time() + 8 * 3600))
    return {"token": token}

@router.post("/register")
def register(username: str = Form(..., min_length=3, max_length=40),
             password: str = Form(..., min_length=8, max_length=100)):
    salt = secrets.token_bytes(16)
    try:
        with connect() as con:
            cur = con.execute(
                "INSERT INTO users (username, salt, password_hash) VALUES (?, ?, ?)",
                (username.strip().lower(), salt, hash_password(password, salt)))
            return new_session(con, cur.lastrowid)
    except sqlite3.IntegrityError:
        raise HTTPException(400, "That username is already taken")

@router.post("/login")
def login(username: str = Form(...), password: str = Form(..., max_length=100)):
    with connect() as con:
        user = con.execute("SELECT * FROM users WHERE username = ?",
                           (username.strip().lower(),)).fetchone()
        if not user or not hmac.compare_digest(
                user["password_hash"], hash_password(password, user["salt"])):
            raise HTTPException(401, "Wrong username or password")
        return new_session(con, user["id"])

def current_user(cred: HTTPAuthorizationCredentials = Depends(bearer)):
    with connect() as con:
        row = con.execute("SELECT user_id FROM sessions WHERE token_hash = ? AND expires > ?",
                          (token_hash(cred.credentials), time.time())).fetchone()
    if not row:
        raise HTTPException(401, "Please log in again")
    return row["user_id"]

@router.post("/logout")
def logout(cred: HTTPAuthorizationCredentials = Depends(bearer)):
    with connect() as con:
        con.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(cred.credentials),))
    return {"ok": True}