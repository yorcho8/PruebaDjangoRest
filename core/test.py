from django.test import TestCase
from django.core.exceptions import ValidationError
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from .models import Customer, Order, Remission, Sale, CreditAssignment

# --- PRUEBAS DE MODELO ---
class RemissionModelTests(TestCase):
    def setUp(self):
        self.customer = Customer.objects.create(name="Test", email="test@test.com")
        self.order = Order.objects.create(customer=self.customer, folio="ORD-TEST")
        self.remission = Remission.objects.create(order=self.order, folio="REM-TEST")

    def test_cannot_close_without_sales(self):
        """Prueba que no se puede cerrar una remisión sin ventas"""
        with self.assertRaises(ValidationError) as ctx:
            self.remission.close()
        self.assertIn("no tiene ninguna venta", str(ctx.exception),
                      "El mensaje de error debería indicar que no hay ventas")

    def test_cannot_close_if_credits_exceed_sales(self):
        """Prueba que no se puede cerrar si los créditos superan las ventas"""
        Sale.objects.create(remission=self.remission, subtotal=100, tax=16)
        CreditAssignment.objects.create(remission=self.remission, amount=200, reason="Prueba")
        with self.assertRaises(ValidationError) as ctx:
            self.remission.close()
        self.assertIn("> total vendido", str(ctx.exception),
                      "El mensaje de error debería indicar que los créditos exceden las ventas")

    def test_can_close_when_valid(self):
        """Prueba que se puede cerrar una remisión que cumple las reglas"""
        Sale.objects.create(remission=self.remission, subtotal=100, tax=16)
        CreditAssignment.objects.create(remission=self.remission, amount=50, reason="Prueba")
        self.remission.close()
        self.remission.refresh_from_db()
        self.assertEqual(self.remission.status, 'closed',
                         "El estado debería ser 'closed' después de cerrar")

# --- PRUEBAS DE API ---
class RemissionAPITests(APITestCase):
    def setUp(self):
        self.customer = Customer.objects.create(name="API Test", email="api@test.com")
        self.order = Order.objects.create(customer=self.customer, folio="ORD-API")
        self.remission = Remission.objects.create(order=self.order, folio="REM-API")

    def test_close_endpoint_fails_without_sales(self):
        """Test obligatorio 1: El cierre falla si la remisión no tiene ventas"""
        url = reverse('remission-close', args=[self.remission.id])
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST,
                         "Debería responder 400 Bad Request")
        self.assertIn("no tiene ninguna venta", response.data['error'],
                      "El mensaje de error debería indicar que no hay ventas")

    def test_close_endpoint_fails_if_credits_exceed_sales(self):
        """Test obligatorio 2: El cierre falla si créditos > ventas"""
        Sale.objects.create(remission=self.remission, subtotal=100, tax=16)
        CreditAssignment.objects.create(remission=self.remission, amount=200, reason="Prueba")
        url = reverse('remission-close', args=[self.remission.id])
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST,
                         "Debería responder 400 Bad Request")
        self.assertIn("> total vendido", response.data['error'],
                      "El mensaje de error debería indicar que los créditos exceden las ventas")

    def test_summary_endpoint(self):
        """Prueba el resumen de remisión"""
        Sale.objects.create(remission=self.remission, subtotal=100, tax=16)
        Sale.objects.create(remission=self.remission, subtotal=200, tax=32)
        CreditAssignment.objects.create(remission=self.remission, amount=50, reason="Prueba")
        url = reverse('remission-summary', args=[self.remission.id])
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_sales'], 348,
                         "El total de ventas debería ser 348")
        self.assertEqual(response.data['total_credits'], 50,
                         "El total de créditos debería ser 50")
        self.assertEqual(response.data['balance'], 298,
                         "El balance debería ser 298")
        self.assertEqual(response.data['sales_count'], 2,
                         "El número de ventas debería ser 2")

# --- PRUEBA DEL REPORTE DIARIO  ---
class DailySalesReportTests(APITestCase):
    def setUp(self):
        customer = Customer.objects.create(name="Report Test")
        order = Order.objects.create(customer=customer, folio="ORD-REP")
        remission = Remission.objects.create(order=order, folio="REM-REP")

        now = timezone.now()
        # Venta HOY
        Sale.objects.create(remission=remission, subtotal=100, tax=16)
        # Venta AYER
        sale_ayer = Sale.objects.create(remission=remission, subtotal=200, tax=32)
        sale_ayer.created_at = now - timedelta(days=1)
        sale_ayer.save()
        # Venta ANTEAYER
        sale_anteayer = Sale.objects.create(remission=remission, subtotal=300, tax=48)
        sale_anteayer.created_at = now - timedelta(days=2)
        sale_anteayer.save()

    def test_report_groups_by_day(self):
        """Test obligatorio 3: El reporte diario agrupa correctamente (mínimo dos días distintos)"""
        today = timezone.now().date()
        yesterday = today - timedelta(days=1)
        day_before = today - timedelta(days=2)

        url = reverse('daily-sales')
        response = self.client.get(f"{url}?from={day_before}&to={today}")
        self.assertEqual(response.status_code, status.HTTP_200_OK,
                         "El reporte debería responder 200 OK")

        # Verificamos que haya 3 días
        self.assertEqual(len(response.data), 3,
                         f"El reporte debería contener 3 días, pero tiene {len(response.data)}")

        # Convertimos las fechas a string para comparar (porque vienen como objeto date en la respuesta)
        fechas = [str(item['date']) for item in response.data]

        self.assertIn(str(today), fechas,
                      f"El día {today} debería estar en el reporte")
        self.assertIn(str(yesterday), fechas,
                      f"El día {yesterday} debería estar en el reporte")
        self.assertIn(str(day_before), fechas,
                      f"El día {day_before} debería estar en el reporte")