from sqlalchemy import create_engine, text, event
from sqlalchemy.orm import sessionmaker, declarative_base

# Database Configuration
DB_USER = "postgres"
DB_PASSWORD = "Z0uadm!n2022"  # Replace with actual password
DB_HOST = "10.0.0.24"
DB_PORT = "5433"
DB_NAME = "zvidzidzo"
DB_SCHEMA_PRIMARY = "aris"
DB_SCHEMA_FALLBACK = "public"

# Create database URL
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Create engine
engine = create_engine(DATABASE_URL, echo=True)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create base class for models
Base = declarative_base()


def check_schema_and_set_search_path(dbapi_conn, connection_record):
    """
    Check if tables exist in aris schema, if not fallback to public schema.
    This function is called for each new database connection.
    """
    cursor = dbapi_conn.cursor()
    
    try:
        # Check if aris schema exists
        cursor.execute(
            "SELECT schema_name FROM information_schema.schemata WHERE schema_name = %s",
            (DB_SCHEMA_PRIMARY,)
        )
        aris_schema_exists = cursor.fetchone() is not None
        
        # Check if academic_years table exists in aris schema
        if aris_schema_exists:
            cursor.execute(
                f"""
                SELECT table_name FROM information_schema.tables 
                WHERE table_schema = %s AND table_name = 'academic_years'
                """,
                (DB_SCHEMA_PRIMARY,)
            )
            table_exists_in_aris = cursor.fetchone() is not None
            
            if table_exists_in_aris:
                cursor.execute(f"SET search_path TO {DB_SCHEMA_PRIMARY}, public")
            else:
                cursor.execute(f"SET search_path TO {DB_SCHEMA_FALLBACK}, public")
        else:
            cursor.execute(f"SET search_path TO {DB_SCHEMA_FALLBACK}, public")
        
        dbapi_conn.commit()
    except Exception as e:
        print(f"Error setting schema: {e}")
        cursor.execute(f"SET search_path TO {DB_SCHEMA_FALLBACK}, public")
        dbapi_conn.commit()
    finally:
        cursor.close()


# Register the event listener
event.listen(engine, "connect", check_schema_and_set_search_path)


def get_db():
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_all_tables():
    """Create all database tables in the determined schema"""
    Base.metadata.create_all(bind=engine)
