# api.py - REST API for the PDF RAG Chatbot
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from datetime import datetime, timedelta
import jwt
import bcrypt
from typing import Optional
import json

# Initialize FastAPI app
app = FastAPI(
    title="PDF RAG Chatbot API",
    description="Secure API for querying PDF documents with AI assistance",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Security
security = HTTPBearer()

# Global chatbot instance (lazy initialization)
chatbot = None

def get_chatbot():
    """Lazy initialization of chatbot instance."""
    global chatbot
    if chatbot is None:
        try:
            from cli import ChatbotCLI
            chatbot = ChatbotCLI()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to initialize chatbot: {str(e)}")
    return chatbot

# JWT Configuration (in production, use proper secrets)
JWT_SECRET = "your-secret-key-change-in-production"
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

# Mock user database (in production, use proper database)
MOCK_USERS = {
    "admin": {
        "password_hash": bcrypt.hashpw("admin123".encode(), bcrypt.gensalt()),
        "role": "admin"
    },
    "user": {
        "password_hash": bcrypt.hashpw("user123".encode(), bcrypt.gensalt()),
        "role": "user"
    }
}

# Pydantic models
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=100)

class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user_role: str

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    user_id: Optional[str] = None

class QueryResponse(BaseModel):
    answer: str
    processing_time: float
    tokens_used: int
    sensitive_data_detected: bool
    timestamp: str

class MetricsResponse(BaseModel):
    total_queries: int
    blocked_queries: int
    sensitive_data_detected: int
    response_time_avg: float
    total_tokens_used: int
    avg_tokens_per_query: float
    injection_attempts_blocked: int
    rate_limit_violations: int
    model_errors: int
    uptime_seconds: float
    block_rate: float
    sensitive_detection_rate: float

class HealthResponse(BaseModel):
    status: str
    version: str
    uptime_seconds: float
    timestamp: str

# Authentication functions
def create_access_token(data: dict):
    """Create JWT access token."""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return encoded_jwt, expire

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify JWT token."""
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.DecodeError:
        raise HTTPException(status_code=401, detail="Invalid token")

def authenticate_user(username: str, password: str):
    """Authenticate user credentials."""
    if username not in MOCK_USERS:
        return False

    user_data = MOCK_USERS[username]
    if bcrypt.checkpw(password.encode(), user_data["password_hash"]):
        return user_data["role"]

    return False

# API endpoints
@app.post("/auth/login")
async def login(request: LoginRequest):
    """Authenticate user and return JWT token."""
    user_role = authenticate_user(request.username, request.password)
    if not user_role:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    access_token, expires_at = create_access_token({"sub": request.username})
    expires_in = int((expires_at - datetime.utcnow()).total_seconds())

    return LoginResponse(
        access_token=access_token,
        expires_in=expires_in,
        user_role=user_role
    )

@app.post("/api/v1/query", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    username: str = Depends(verify_token)
):
    """Query the PDF documents with security protections."""
    try:
        # Process the query
        chatbot_instance = get_chatbot()
        answer = chatbot_instance.ask_question(request.question)

        # Extract metadata (in a real implementation, modify chatbot to return structured data)
        # For now, return mock metadata
        return QueryResponse(
            answer=answer,
            processing_time=1.5,  # Mock value
            tokens_used=150,      # Mock value
            sensitive_data_detected=False,  # Mock value
            timestamp=datetime.utcnow().isoformat()
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal server error")

@app.get("/api/v1/metrics", response_model=MetricsResponse)
async def get_metrics(username: str = Depends(verify_token)):
    """Get security and performance metrics."""
    chatbot_instance = get_chatbot()
    metrics = chatbot_instance.metrics.get_metrics()
    return MetricsResponse(**metrics)

@app.get("/api/v1/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    chatbot_instance = get_chatbot()
    metrics = chatbot_instance.metrics.get_metrics()
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        uptime_seconds=metrics["uptime_seconds"],
        timestamp=datetime.utcnow().isoformat()
    )

@app.get("/api/v1/logs")
async def get_recent_logs(
    limit: int = 10,
    username: str = Depends(verify_token)
):
    """Get recent security logs (admin only)."""
    # In production, check if user has admin role
    try:
        with open('chatbot_security.jsonl', 'r') as f:
            lines = f.readlines()[-limit:]
            logs = [json.loads(line) for line in lines]
        return {"logs": logs}
    except FileNotFoundError:
        return {"logs": []}

# Error handlers
# @app.exception_handler(HTTPException)
# async def http_exception_handler(request, exc):
#     return {
#         "error": True,
#         "message": exc.detail,
#         "status_code": exc.status_code
#     }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)