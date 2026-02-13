from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db.models import Sum, Count
from django.db.models.functions import TruncDate
from django.utils.dateparse import parse_date
from django.core.exceptions import ValidationError
from .models import Customer, Order, Remission, Sale, CreditAssignment
from .serializers import (
    CustomerSerializer, OrderSerializer, RemissionSerializer,
    SaleSerializer, CreditAssignmentSerializer
)

# ---------- CRUD estándar ----------
class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer

class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.select_related('customer').all()
    serializer_class = OrderSerializer

class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.select_related('remission').all()
    serializer_class = SaleSerializer

class CreditAssignmentViewSet(viewsets.ModelViewSet):
    queryset = CreditAssignment.objects.select_related('remission').all()
    serializer_class = CreditAssignmentSerializer

# ---------- Remisones con acciones personalizadas ----------
class RemissionViewSet(viewsets.ModelViewSet):
    queryset = Remission.objects.select_related('order__customer') \
                                .prefetch_related('sales', 'credits').all()
    serializer_class = RemissionSerializer

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        remission = self.get_object()
        try:
            remission.close() 
            return Response({'status': 'cerrada'}, status=status.HTTP_200_OK)
        except ValidationError as e:
            return Response({'error': e.message}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['get'])
    def summary(self, request, pk=None):
        remission = self.get_object()
        total_sales = sum(s.subtotal + s.tax for s in remission.sales.all())
        total_credits = sum(c.amount for c in remission.credits.all())
        data = {
            'total_sales': total_sales,
            'total_credits': total_credits,
            'balance': total_sales - total_credits,
            'sales_count': remission.sales.count()
        }
        return Response(data)

# Reporte ventas 
class DailySalesReportView(APIView):
    def get(self, request):
        from_date = request.query_params.get('from')
        to_date = request.query_params.get('to')
        if not from_date or not to_date:
            return Response(
                {'error': 'Parámetros from y to requeridos (YYYY-MM-DD)'},
                status=status.HTTP_400_BAD_REQUEST
            )
        start = parse_date(from_date)
        end = parse_date(to_date)
        if not start or not end:
            return Response(
                {'error': 'Formato de fecha inválido. Use YYYY-MM-DD'},
                status=status.HTTP_400_BAD_REQUEST
            )

        report = (Sale.objects
                  .filter(created_at__date__range=[start, end])
                  .annotate(date=TruncDate('created_at'))
                  .values('date')
                  .annotate(
                      total_sales=Sum('subtotal') + Sum('tax'),
                      total_tax=Sum('tax'),
                      sales_count=Count('id')
                  )
                  .order_by('date'))
        return Response(report)