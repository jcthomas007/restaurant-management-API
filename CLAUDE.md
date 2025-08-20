# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Essential Commands

### Development Setup
```bash
# Quick start with Docker (recommended)
docker-compose up -d
docker-compose exec api alembic upgrade head
docker-compose exec api python scripts/startup.py  # Seeds common allergens

# Local development
pip install -r requirements.txt
cp .env.example .env  # Configure environment variables
alembic upgrade head
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Database Operations
```bash
# Create new migration
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Downgrade migration
alembic downgrade -1

# Seed allergens (run after initial setup)
python scripts/startup.py
```

### Testing & Quality
```bash
# Run tests (when implemented)
pytest
pytest --cov=app
pytest tests/test_restaurants.py  # Single test file

# Code formatting
black .
isort .
flake8 .
```

### Docker Operations
```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs api
docker-compose logs -f api  # Follow logs

# Execute commands in container
docker-compose exec api alembic upgrade head
docker-compose exec api python scripts/startup.py

# Rebuild after code changes
docker-compose build api
```

## Architecture Overview

### Core Patterns

**Service Layer Architecture**: Business logic is encapsulated in service classes (`app/services/`) that are consumed by FastAPI endpoints. Services handle complex operations and database interactions.

**Async-First Design**: All database operations use SQLAlchemy async sessions. Authentication, file operations, and external service calls are also async.

**Resource-Based Access Control**: Users have access to restaurants through `UserRestaurantAccess` mapping. Most endpoints verify restaurant access before allowing operations.

### Key Components

**Authentication Flow**: 
1. External service token validation (primary)
2. JWT validation (fallback) 
3. Automatic user creation on first access
4. Restaurant access verification per request

**Menu Versioning System**:
- `Working` - Editable drafts
- `Live` - Published version (read-only, only one per restaurant)
- `Archived` - Historical versions
- Publishing workflow: Working → Live (archives previous Live)

**File Upload Pipeline**:
1. Validation (type, size, content verification)
2. AWS S3 upload with organized paths
3. URL storage in database
4. Used for restaurant logos and menu item images

### Database Relationships

**Core Hierarchy**:
```
Restaurant → MenuVersion → MenuCategory → MenuItem
                ↓
User ←→ UserRestaurantAccess ←→ Restaurant
                ↓
MenuItem ↔ MenuItemAllergen ↔ Allergen
```

**Critical Constraints**:
- Only one `Live` menu version per restaurant
- Menu modifications blocked when version is `Live` 
- Cascade deletes: MenuVersion → Categories → Items
- User-Restaurant access required for all operations

### Service Layer Organization

**RestaurantService**: CRUD operations, logo management, user access grants
**MenuService**: Version lifecycle (create, publish, archive), category management  
**MenuItemService**: Item CRUD, reordering, availability toggles, allergen associations
**FileService**: S3 uploads, validation, security checks
**BulkOperationService**: CSV/JSON import/export with background processing
**AllergenService**: Predefined allergen management and seeding

### API Structure

**Endpoint Patterns**:
- `/restaurants/{id}/*` - Restaurant-scoped operations
- `/menu-versions/{id}/*` - Version-scoped operations  
- `/categories/{id}/*` - Category-scoped operations
- `/items/{id}/*` - Item-scoped operations

**Access Verification**: Each endpoint validates user access to the relevant restaurant through dependency injection before allowing operations.

### Configuration System

**Environment-based**: Uses Pydantic Settings with `.env` file support. Key configurations:
- Database URLs (async PostgreSQL)
- AWS S3 credentials and bucket
- External auth service URL
- File upload limits and allowed types
- CORS origins

### Error Handling

**Structured Exceptions**: Custom exception classes in `app/core/exceptions.py` that map to proper HTTP status codes with consistent JSON error format.

## Important Notes

**Database Migrations**: Always run `alembic upgrade head` after pulling changes. Create migrations for model changes.

**Environment Setup**: Copy `.env.example` to `.env` and configure AWS, database, and auth settings before starting.

**Authentication Testing**: Use JWT tokens in development or configure external auth service URL. All endpoints require valid authentication.

**Menu Version States**: Be careful when modifying menu versions - only `Working` versions can be edited. Use publish/archive operations to change states.

**File Uploads**: Require proper AWS S3 configuration. File validation includes type checking, size limits, and content verification.

**Access Control**: Users need explicit access to restaurants via `UserRestaurantAccess`. Restaurant creators automatically get access.