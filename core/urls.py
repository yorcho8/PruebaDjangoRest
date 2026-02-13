from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CustomerViewSet, OrderViewSet, RemissionViewSet,
    SaleViewSet, CreditAssignmentViewSet, DailySalesReportView
)

router = DefaultRouter()
router.register(r'customers', CustomerViewSet)
router.register(r'orders', OrderViewSet)
router.register(r'remissions', RemissionViewSet)
router.register(r'sales', SaleViewSet)
router.register(r'credit-assignments', CreditAssignmentViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('reports/daily-sales/', DailySalesReportView.as_view(), name='daily-sales'),
]