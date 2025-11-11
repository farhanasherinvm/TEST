from django.test import TestCase
from django.db import connection 
from decimal import Decimal
from .models import Category, Product 


class ProductFilteringTestCase(TestCase):
    
    def setUp(self):

        self.category_a = Category.objects.create(name='Electronics', slug='electronics')
        self.category_b = Category.objects.create(name='Books', slug='books')

        # Create products to test all filtering conditions:
        # 1. Included: Correct Category, Active, In Range, Newer (p2_new)
        self.p2_new = Product.objects.create(sku='E005', name='Newest Active Item', price=Decimal('45.00'), category=self.category_a)
        # 2. Included: Correct Category, Active, In Range, Older (p1_old)
        self.p1_old = Product.objects.create(sku='E001', name='Older Active Item', price=Decimal('25.00'), category=self.category_a)
        # 3. Excluded: Inactive (p3_inactive)
        self.p3_inactive = Product.objects.create(sku='E002', name='Inactive Item', price=Decimal('30.00'), is_active=False, category=self.category_a)
        # 4. Excluded: Wrong Category (p4_wrong_cat)
        self.p4_wrong_cat = Product.objects.create(sku='B001', name='Wrong Cat Book', price=Decimal('15.00'), category=self.category_b)
        # 5. Excluded: Price Out of Range (p5_expensive)
        self.p5_expensive = Product.objects.create(sku='E003', name='Expensive Item', price=Decimal('100.00'), category=self.category_a)


    # --- Test 1: Functionality, Filtering, and Ordering ---
    def test_complex_filter_functionality(self):
        """Tests that the correct products are returned and correctly ordered (created_at DESC)."""
        
        category_id = self.category_a.id
        min_price = 10.00
        max_price = 50.00
        
        filtered_products = Product.objects.filter_and_optimize(
            category_id=category_id, 
            min_price=min_price, 
            max_price=max_price
        )
        
        # A. Verify count (Should be p1_old and p2_new = 2)
        self.assertEqual(filtered_products.count(), 2, "Should return exactly two products.")
        
        # B. Verify content (Check that only the correct IDs are present)
        product_ids = {p.id for p in filtered_products}
        self.assertIn(self.p1_old.id, product_ids)
        self.assertIn(self.p2_new.id, product_ids)
        self.assertNotIn(self.p3_inactive.id, product_ids, "Inactive product was incorrectly included.")
        
        # C. Verify Ordering (created_at DESC)
        results = list(filtered_products)
        # p2_new was created later, so it should be first in the list.
        self.assertEqual(results[0].id, self.p2_new.id, "Results must be ordered by created_at DESC.")
        self.assertEqual(results[1].id, self.p1_old.id)


    # --- Test 2: N+1 Optimization ---
    def test_n_plus_1_optimization(self):
        """Tests that select_related is working, preventing the N+1 query problem."""
        
        category_id = self.category_a.id
        min_price = 10.00
        max_price = 50.00

        # assertNumQueries(1) ensures only the initial SELECT query runs.
        # It catches the N+1 problem if any query is triggered inside the context block.
        with self.assertNumQueries(1):
            filtered_products = Product.objects.filter_and_optimize(
                category_id=category_id, 
                min_price=min_price, 
                max_price=max_price
            )
            
            # Iterating and accessing the related field (product.category) 
            # This should use the data fetched via JOIN in the first query.
            for product in filtered_products:
                self.assertEqual(product.category.name, 'Electronics')