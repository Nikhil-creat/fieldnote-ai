import hmac, time
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .config import S

bearer = HTTPBearer(auto_error=False)
_hits = {}

def check_login(username, password):
    u = S.users.get(username)
    return u[1] if u and hmac.compare_digest(u[0], password) else None

def make_token(sub, role):
    return jwt.encode({"sub": sub, "role": role, "exp": int(time.time()) + 8 * 3600}, S.jwt_secret, algorithm="HS256")

def current_user(request: Request, cred: HTTPAuthorizationCredentials = Depends(bearer)):
    if S.auth_disabled: return {"sub": "dev", "role": "admin"}
    key = request.headers.get("x-api-key")
    if S.service_key and key and hmac.compare_digest(key, S.service_key): return {"sub": "service", "role": "field_tech"}
    if not cred: raise HTTPException(401, "Authentication required")
    try: return jwt.decode(cred.credentials, S.jwt_secret, algorithms=["HS256"])
    except jwt.PyJWTError: raise HTTPException(401, "Invalid or expired token")

def require(*roles):
    def dep(u=Depends(current_user)):
        if u.get("role") not in roles and u.get("role") != "admin": raise HTTPException(403, "Insufficient role")
        return u
    return dep

def rate_limit(request: Request):
    ip = request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "?")
    now = time.time()
    q = [t for t in _hits.get(ip, []) if now - t < 60]
    if len(q) >= S.rate_per_min: raise HTTPException(429, "Too many requests")
    q.append(now); _hits[ip] = q

def metrics_auth(request: Request, cred: HTTPAuthorizationCredentials = Depends(bearer)):
    if S.metrics_token and cred and hmac.compare_digest(cred.credentials, S.metrics_token): return {"sub": "prometheus", "role": "admin"}
    u = current_user(request, cred)
    if u.get("role") != "admin": raise HTTPException(403, "Insufficient role")
    return u
