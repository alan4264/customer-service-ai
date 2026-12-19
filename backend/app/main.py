from fastapi import FastAPI

from app.database import Base, engine
from app.routers import chat, orders, tickets, rag

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Customer Service AI Backend",
    description="Backend APIs for an AI-powered customer service system",
    version="1.0.0"
)

# Register API routers
app.include_router(chat.router)
app.include_router(orders.router)
app.include_router(tickets.router)
app.include_router(rag.router)



@app.get("/")
def root():
    return {
        "message": "Customer Service AI Backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
