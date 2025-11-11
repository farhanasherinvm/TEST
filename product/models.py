from django.db import models

# Create your models here.
from django.db import models
from django.db.models import QuerySet, Manager

# --- 1. Custom Product QuerySet/Manager for Optimized Filtering ---

class ProductQuerySet(QuerySet):
    """
    Custom QuerySet with a method for the complex product filtering API.
    """
    def filter_and_optimize(self, category_id: int, min_price: float, max_price: float):
        """
        Handles the complex filtering:
        1. Filters by category and is_active=True.
        2. Filters by price range.
        3. Orders by created_at descending.
        4. Uses select_related to prevent the N+1 problem.
        """
        
        # 4. N+1 Optimization: Use select_related to fetch the ForeignKey (category) 
        # in the initial query, avoiding a query per product when accessing the category.
        return self.select_related('category').filter(
            # Filter criteria
            is_active=True,
            category_id=category_id,
            price__range=(min_price, max_price)
        ).order_by('-created_at') # Order by created_at descending


class ProductManager(Manager.from_queryset(ProductQuerySet)):
    """
    Custom Manager that inherits all methods from ProductQuerySet (like filter_and_optimize)
    and exposes them directly on Product.objects.
    """
    pass
# --- 2. Category Model ---

class Category(models.Model):
    """
    Model for product categories (medium-cardinality).
    """
    name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=255, unique=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ('name',)

    def __str__(self):
        return self.name

# --- 3. Product Model ---

class Product(models.Model):
    """
    The core E-commerce Product model.
    """
    # Core Requirements: Fields
    sku = models.CharField(max_length=50, unique=True, db_index=True) # Unique ID, high-cardinality
    name = models.CharField(max_length=500) # Searchable text
    price = models.DecimalField(max_digits=10, decimal_places=2) # Decimal field
    is_active = models.BooleanField(default=True) # Boolean field, low-cardinality
    category = models.ForeignKey(
        Category, 
        on_delete=models.PROTECT, 
        related_name='products'
    ) # ForeignKey
    created_at = models.DateTimeField(auto_now_add=True) # DateTime field

    # ORM Mastery: Use the custom manager
    objects = ProductManager()

    # 3. Database Indexing: Crucial Index Definition and Justification
    class Meta:
        # Define the most efficient **composite B-Tree index** to support the complex query:
        # WHERE is_active=True AND category_id=X AND price BETWEEN A AND B ORDER BY created_at DESC
        indexes = [
            # The order is: Equality filters (is_active, category), Range filter (price), Ordering (-created_at)
            models.Index(fields=['is_active', 'category', 'price', '-created_at'], name='product_filter_idx'),
        ]
        
        ordering = ('name',) # Default ordering

    def __str__(self):
        return f"{self.name} ({self.sku})"