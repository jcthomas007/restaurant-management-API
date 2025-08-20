from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Dict, Any, Optional
from uuid import UUID
import csv
import json
import io
from datetime import datetime
from fastapi import UploadFile

from app.models.bulk_operation import BulkOperation
from app.models.menu import MenuVersion, MenuCategory, MenuItem as MenuItemModel
from app.models.allergen import Allergen as AllergenModel
from app.schemas.bulk_operation import BulkOperationCreate, BulkOperationStatus
from app.services.file_service import FileService
from app.core.exceptions import NotFoundException, ValidationException, BusinessLogicException


class BulkOperationService:
    
    @staticmethod
    async def create_export_operation(
        db: AsyncSession,
        restaurant_id: UUID,
        export_data: BulkOperationCreate,
        user_id: UUID
    ) -> BulkOperation:
        """Create export operation"""
        # Verify version exists if specified
        if export_data.version_id:
            version = await db.execute(
                select(MenuVersion).where(
                    MenuVersion.id == export_data.version_id,
                    MenuVersion.restaurant_id == restaurant_id
                )
            )
            if not version.scalar_one_or_none():
                raise NotFoundException("Menu version not found")
        
        operation = BulkOperation(
            restaurant_id=restaurant_id,
            operation_type="export",
            file_format=export_data.format,
            status=BulkOperationStatus.PROCESSING.value,
            created_by=user_id
        )
        
        db.add(operation)
        await db.commit()
        await db.refresh(operation)
        
        # Process export asynchronously (in real implementation, use background tasks)
        await BulkOperationService._process_export(db, operation, export_data.version_id)
        
        return operation
    
    @staticmethod
    async def create_import_operation(
        db: AsyncSession,
        restaurant_id: UUID,
        file: UploadFile,
        user_id: UUID
    ) -> BulkOperation:
        """Create import operation"""
        # Validate file format
        file_format = None
        if file.filename.endswith('.csv'):
            file_format = "csv"
        elif file.filename.endswith('.json'):
            file_format = "json"
        else:
            raise ValidationException("Unsupported file format. Use CSV or JSON")
        
        operation = BulkOperation(
            restaurant_id=restaurant_id,
            operation_type="import",
            file_format=file_format,
            status=BulkOperationStatus.PROCESSING.value,
            created_by=user_id
        )
        
        db.add(operation)
        await db.commit()
        await db.refresh(operation)
        
        # Process import asynchronously (in real implementation, use background tasks)
        await BulkOperationService._process_import(db, operation, file)
        
        return operation
    
    @staticmethod
    async def get_bulk_operation(
        db: AsyncSession,
        operation_id: UUID
    ) -> Optional[BulkOperation]:
        """Get bulk operation by ID"""
        result = await db.execute(
            select(BulkOperation).where(BulkOperation.id == operation_id)
        )
        return result.scalar_one_or_none()
    
    @staticmethod
    async def get_bulk_operations_history(
        db: AsyncSession,
        restaurant_id: UUID,
        page: int = 1,
        limit: int = 20
    ) -> List[BulkOperation]:
        """Get bulk operations history for restaurant"""
        offset = (page - 1) * limit
        
        result = await db.execute(
            select(BulkOperation)
            .where(BulkOperation.restaurant_id == restaurant_id)
            .order_by(BulkOperation.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return result.scalars().all()
    
    @staticmethod
    async def _process_export(
        db: AsyncSession,
        operation: BulkOperation,
        version_id: Optional[UUID] = None
    ):
        """Process export operation"""
        try:
            # Get menu data
            if version_id:
                # Export specific version
                query = (
                    select(MenuVersion)
                    .where(MenuVersion.id == version_id)
                )
            else:
                # Export live version
                query = (
                    select(MenuVersion)
                    .where(
                        MenuVersion.restaurant_id == operation.restaurant_id,
                        MenuVersion.status == "Live"
                    )
                )
            
            result = await db.execute(query)
            menu_version = result.scalar_one_or_none()
            
            if not menu_version:
                raise NotFoundException("No menu version found for export")
            
            # Get categories and items
            categories_result = await db.execute(
                select(MenuCategory)
                .where(MenuCategory.menu_version_id == menu_version.id)
                .order_by(MenuCategory.sort_order)
            )
            categories = categories_result.scalars().all()
            
            export_data = []
            for category in categories:
                items_result = await db.execute(
                    select(MenuItemModel)
                    .where(MenuItem.category_id == category.id)
                    .order_by(MenuItem.sort_order)
                )
                items = items_result.scalars().all()
                
                for item in items:
                    export_data.append({
                        'category_name': category.name,
                        'item_name': item.name,
                        'description': item.description or '',
                        'price': float(item.price),
                        'ingredients': ','.join(item.ingredients or []),
                        'custom_allergen_info': item.custom_allergen_info or '',
                        'is_available': item.is_available
                    })
            
            # Generate file content
            if operation.file_format == "csv":
                file_content = BulkOperationService._generate_csv(export_data)
                filename = f"menu_export_{operation.id}.csv"
            else:  # JSON
                file_content = BulkOperationService._generate_json(export_data, categories)
                filename = f"menu_export_{operation.id}.json"
            
            # Upload to S3
            file_url = await BulkOperationService._upload_export_file(
                file_content, filename, operation.file_format
            )
            
            # Update operation
            operation.status = BulkOperationStatus.COMPLETED.value
            operation.file_url = file_url
            operation.results = {
                "items_exported": len(export_data),
                "categories_exported": len(categories)
            }
            operation.completed_at = datetime.utcnow()
            
        except Exception as e:
            operation.status = BulkOperationStatus.FAILED.value
            operation.results = {"error": str(e)}
            operation.completed_at = datetime.utcnow()
        
        await db.commit()
    
    @staticmethod
    async def _process_import(
        db: AsyncSession,
        operation: BulkOperation,
        file: UploadFile
    ):
        """Process import operation"""
        try:
            # Read file content
            content = await file.read()
            
            if operation.file_format == "csv":
                import_data = BulkOperationService._parse_csv(content.decode('utf-8'))
            else:  # JSON
                import_data = BulkOperationService._parse_json(content.decode('utf-8'))
            
            # Create working menu version for import
            from app.services.menu_service import MenuService
            from app.schemas.menu import MenuVersionCreate
            
            version_data = MenuVersionCreate(
                version_name=f"Import_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )
            
            menu_version = await MenuService.create_menu_version(
                db, operation.restaurant_id, version_data, operation.created_by
            )
            
            # Process import data
            results = await BulkOperationService._import_menu_data(
                db, menu_version.id, import_data
            )
            
            # Update operation
            operation.status = BulkOperationStatus.COMPLETED.value
            operation.results = results
            operation.completed_at = datetime.utcnow()
            
        except Exception as e:
            operation.status = BulkOperationStatus.FAILED.value
            operation.results = {"error": str(e)}
            operation.completed_at = datetime.utcnow()
        
        await db.commit()
    
    @staticmethod
    def _generate_csv(export_data: List[Dict[str, Any]]) -> bytes:
        """Generate CSV content"""
        if not export_data:
            return b""
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=export_data[0].keys())
        writer.writeheader()
        writer.writerows(export_data)
        
        return output.getvalue().encode('utf-8')
    
    @staticmethod
    def _generate_json(export_data: List[Dict[str, Any]], categories: List[MenuCategory]) -> bytes:
        """Generate JSON content"""
        # Group items by category
        categories_data = []
        category_items = {}
        
        for item in export_data:
            cat_name = item['category_name']
            if cat_name not in category_items:
                category_items[cat_name] = []
            
            item_data = {k: v for k, v in item.items() if k != 'category_name'}
            category_items[cat_name].append(item_data)
        
        # Build category structure
        for category in categories:
            if category.name in category_items:
                categories_data.append({
                    "name": category.name,
                    "description": category.description,
                    "items": category_items[category.name]
                })
        
        json_data = {"categories": categories_data}
        return json.dumps(json_data, indent=2).encode('utf-8')
    
    @staticmethod
    def _parse_csv(content: str) -> List[Dict[str, Any]]:
        """Parse CSV content"""
        reader = csv.DictReader(io.StringIO(content))
        return list(reader)
    
    @staticmethod
    def _parse_json(content: str) -> Dict[str, Any]:
        """Parse JSON content"""
        return json.loads(content)
    
    @staticmethod
    async def _upload_export_file(content: bytes, filename: str, file_format: str) -> str:
        """Upload export file to S3"""
        # Mock implementation - in real app, upload to S3
        return f"https://example.com/exports/{filename}"
    
    @staticmethod
    async def _import_menu_data(
        db: AsyncSession,
        menu_version_id: UUID,
        import_data: Any
    ) -> Dict[str, Any]:
        """Import menu data into database"""
        from app.services.menu_service import MenuService
        from app.schemas.menu import CategoryCreate, MenuItemCreate
        
        categories_created = 0
        items_created = 0
        
        if isinstance(import_data, list):  # CSV format
            # Group items by category
            category_items = {}
            for row in import_data:
                cat_name = row.get('category_name', 'Uncategorized')
                if cat_name not in category_items:
                    category_items[cat_name] = []
                category_items[cat_name].append(row)
            
            # Create categories and items
            for cat_name, items in category_items.items():
                category_data = CategoryCreate(
                    name=cat_name,
                    sort_order=categories_created
                )
                
                category = await MenuService.create_category(db, menu_version_id, category_data)
                categories_created += 1
                
                for item_data in items:
                    menu_item_data = MenuItemCreate(
                        name=item_data.get('item_name', 'Unnamed Item'),
                        description=item_data.get('description', ''),
                        price=float(item_data.get('price', 0)),
                        ingredients=item_data.get('ingredients', '').split(',') if item_data.get('ingredients') else [],
                        custom_allergen_info=item_data.get('custom_allergen_info', ''),
                        is_available=str(item_data.get('is_available', 'true')).lower() == 'true',
                        sort_order=items_created
                    )
                    
                    from app.services.menu_item_service import MenuItemService
                    await MenuItemService.create_menu_item(db, category.id, menu_item_data)
                    items_created += 1
        
        elif isinstance(import_data, dict):  # JSON format
            for cat_data in import_data.get('categories', []):
                category_data = CategoryCreate(
                    name=cat_data.get('name', 'Unnamed Category'),
                    description=cat_data.get('description', ''),
                    sort_order=categories_created
                )
                
                category = await MenuService.create_category(db, menu_version_id, category_data)
                categories_created += 1
                
                for item_data in cat_data.get('items', []):
                    menu_item_data = MenuItemCreate(
                        name=item_data.get('item_name', 'Unnamed Item'),
                        description=item_data.get('description', ''),
                        price=float(item_data.get('price', 0)),
                        ingredients=item_data.get('ingredients', []),
                        custom_allergen_info=item_data.get('custom_allergen_info', ''),
                        is_available=item_data.get('is_available', True),
                        sort_order=items_created
                    )
                    
                    from app.services.menu_item_service import MenuItemService
                    await MenuItemService.create_menu_item(db, category.id, menu_item_data)
                    items_created += 1
        
        return {
            "categories_created": categories_created,
            "items_created": items_created
        }