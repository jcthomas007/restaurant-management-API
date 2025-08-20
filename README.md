# Restaurant Management API

A comprehensive FastAPI-based REST API for restaurant onboarding, menu management, and menu item administration. Built with modern async Python, PostgreSQL, and AWS S3 integration.

## Features

- 🏪 **Restaurant Management**: Create, update, and manage restaurant profiles
- 📋 **Menu Versioning**: Support for working, live, and archived menu versions
- 🍽️ **Menu Items**: Full CRUD operations with image uploads and allergen management  
- 📤 **Bulk Operations**: Import/export menus via CSV or JSON
- 🔒 **Authentication**: External token validation with JWT fallback
- 📁 **File Storage**: AWS S3 integration for image uploads
- 🐘 **PostgreSQL**: Async database operations with SQLAlchemy
- 📊 **Pagination**: Built-in pagination for large datasets
- ✅ **Validation**: Comprehensive input validation with Pydantic
- 🐳 **Docker**: Full containerization support

## Technology Stack

- **Backend**: Python 3.11+ with FastAPI
- **Database**: PostgreSQL with SQLAlchemy ORM (async)
- **Cache**: Redis for caching and rate limiting
- **Storage**: AWS S3 for file uploads
- **Authentication**: External service integration + JWT
- **Testing**: pytest with async support
- **Documentation**: OpenAPI/Swagger auto-generated

## Quick Start

### Using Docker (Recommended)

1. **Clone the repository**
```bash
git clone <repository-url>
cd restaurant-management-API
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start the services**
```bash
docker-compose up -d
```

4. **Run database migrations**
```bash
docker-compose exec api alembic upgrade head
```

5. **Seed common allergens** (optional)
```bash
docker-compose exec api python -c "
import asyncio
from app.core.database import AsyncSessionLocal
from app.services.allergen_service import AllergenService

async def seed():
    async with AsyncSessionLocal() as db:
        await AllergenService.seed_common_allergens(db)

asyncio.run(seed())
"
```

The API will be available at `http://localhost:8000`

### Local Development

1. **Install dependencies**
```bash
pip install -r requirements.txt
```

2. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Start PostgreSQL and Redis** (or use docker-compose for just these services)
```bash
docker-compose up -d db redis
```

4. **Run database migrations**
```bash
alembic upgrade head
```

5. **Start the development server**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs  
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/api/v1/openapi.json

## Environment Variables

Key environment variables (see `.env.example` for full list):

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost/restaurant_db

# AWS S3 (for file uploads)
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_S3_BUCKET=your-bucket-name

# External Auth Service
EXTERNAL_AUTH_SERVICE_URL=https://your-auth-service.com
JWT_SECRET_KEY=your-jwt-secret

# CORS
ALLOWED_ORIGINS=http://localhost:3000,https://your-frontend.com
```

## API Endpoints

### Restaurant Management
- `GET /api/v1/restaurants` - List user's restaurants
- `POST /api/v1/restaurants` - Create restaurant
- `GET /api/v1/restaurants/{id}` - Get restaurant details
- `PUT /api/v1/restaurants/{id}` - Update restaurant
- `DELETE /api/v1/restaurants/{id}` - Delete restaurant
- `POST /api/v1/restaurants/{id}/logo` - Upload restaurant logo

### Menu Version Management  
- `GET /api/v1/restaurants/{id}/menu-versions` - List menu versions
- `POST /api/v1/restaurants/{id}/menu-versions` - Create menu version
- `GET /api/v1/menu-versions/{id}` - Get menu version details
- `PUT /api/v1/menu-versions/{id}` - Update menu version
- `POST /api/v1/menu-versions/{id}/publish` - Publish menu version
- `POST /api/v1/menu-versions/{id}/archive` - Archive menu version
- `DELETE /api/v1/menu-versions/{id}` - Delete menu version

### Menu Categories
- `GET /api/v1/menu-versions/{id}/categories` - List categories
- `POST /api/v1/menu-versions/{id}/categories` - Create category
- `PUT /api/v1/categories/{id}` - Update category
- `PUT /api/v1/menu-versions/{id}/categories/reorder` - Reorder categories
- `DELETE /api/v1/categories/{id}` - Delete category

### Menu Items
- `GET /api/v1/categories/{id}/items` - List items (paginated)
- `POST /api/v1/categories/{id}/items` - Create menu item
- `GET /api/v1/items/{id}` - Get item details
- `PUT /api/v1/items/{id}` - Update menu item
- `POST /api/v1/items/{id}/image` - Upload item image
- `PUT /api/v1/categories/{id}/items/reorder` - Reorder items
- `PATCH /api/v1/items/{id}/availability` - Toggle availability
- `DELETE /api/v1/items/{id}` - Delete menu item

### Allergen Management
- `GET /api/v1/allergens` - List all allergens
- `GET /api/v1/items/{id}/allergens` - Get item allergens
- `PUT /api/v1/items/{id}/allergens` - Set item allergens

### Bulk Operations
- `POST /api/v1/restaurants/{id}/export` - Export menu data
- `POST /api/v1/restaurants/{id}/import` - Import menu data
- `GET /api/v1/bulk-operations/{id}` - Get operation status
- `GET /api/v1/restaurants/{id}/bulk-operations` - List operation history

## Database Schema

The database uses PostgreSQL with the following main tables:
- `users` - User accounts (linked to external auth)
- `restaurants` - Restaurant profiles
- `user_restaurant_access` - User-restaurant access mapping
- `menu_versions` - Menu versions (Live/Working/Archived)
- `menu_categories` - Menu categories within versions
- `menu_items` - Individual menu items
- `allergens` - Predefined allergen types
- `menu_item_allergens` - Menu item allergen associations
- `bulk_operations` - Import/export operation tracking

## Authentication

The API uses external authentication with JWT fallback:

1. **External Service**: Validates tokens with configured auth service
2. **JWT Fallback**: Falls back to JWT validation if external service is unavailable  
3. **User Creation**: Automatically creates local user records on first access

All endpoints require a valid `Authorization: Bearer <token>` header.

## File Uploads

File uploads are handled via AWS S3:
- **Supported formats**: JPEG, PNG
- **Size limit**: 1MB (configurable)
- **Security**: File type validation, virus scanning ready
- **Storage**: Organized by resource type (`restaurants/{id}/logo`, `menu-items/{id}`)

## Bulk Import/Export Formats

### CSV Format
```csv
category_name,item_name,description,price,ingredients,allergens,custom_allergen_info
"Appetizers","Bruschetta","Fresh tomatoes on bread",8.99,"tomatoes,basil,bread","Gluten","Contains wheat"
```

### JSON Format
```json
{
  "categories": [
    {
      "name": "Appetizers",
      "description": "Start your meal right",
      "items": [
        {
          "item_name": "Bruschetta", 
          "description": "Fresh tomatoes on bread",
          "price": 8.99,
          "ingredients": ["tomatoes", "basil", "bread"],
          "allergen_names": ["Gluten"],
          "custom_allergen_info": "Contains wheat"
        }
      ]
    }
  ]
}
```

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app

# Run specific test file
pytest tests/test_restaurants.py
```

## Development

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "Description of changes"

# Apply migrations
alembic upgrade head

# Downgrade migration
alembic downgrade -1
```

### Code Quality

```bash
# Format code
black .

# Sort imports  
isort .

# Lint code
flake8 .

# Type checking
mypy .
```

## Deployment

The application is designed for cloud deployment with:
- **Docker**: Production-ready containerization
- **Health checks**: Built-in health endpoint
- **Logging**: Structured logging support  
- **Monitoring**: Ready for APM integration
- **Scaling**: Async design for high concurrency

## Security Features

- ✅ Authentication required on all endpoints
- ✅ Input validation and sanitization  
- ✅ SQL injection prevention via ORM
- ✅ File upload security (type/size validation)
- ✅ Rate limiting support
- ✅ CORS configuration
- ✅ No secrets in logs or responses

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Run the test suite
6. Submit a pull request

## License

This project is licensed under the MIT License.