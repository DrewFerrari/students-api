from fastapi import FastAPI

from database import create_all_tables

from routes import app_testing_routes, academic_routes
from routes.student_routes import student_router

# Create tables on startup
create_all_tables()

# FastAPI app
app = FastAPI()

@app.get("/")
def home():
    return {"message": "Students API is running"}

# Include routers
app.include_router(app_testing_routes.router)
app.include_router(academic_routes.router)
app.include_router(student_router)


