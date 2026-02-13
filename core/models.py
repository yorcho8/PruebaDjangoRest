from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal

class Customer(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name

class Order(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='orders')
    folio = models.CharField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.folio

class Remission(models.Model):
    STATUS_CHOICES = (
        ('open', 'Abierta'),
        ('closed', 'Cerrada'),
    )
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name='remissions')
    folio = models.CharField(max_length=50, unique=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='open')
    created_at = models.DateTimeField(auto_now_add=True)

    def can_be_closed(self):
        total_sales = sum(s.subtotal + s.tax for s in self.sales.all())
        if total_sales == 0:
            return False, "La remisión no tiene ninguna venta asociada."
        total_credits = sum(c.amount for c in self.credits.all())
        if total_credits > total_sales:
            return False, f"Créditos ({total_credits}) > total vendido ({total_sales})."
        return True, None

    def close(self):
        from django.db import transaction
        from django.core.exceptions import ValidationError
        with transaction.atomic():
            can, msg = self.can_be_closed()
            if not can:
                raise ValidationError(msg)
            self.status = 'closed'
            self.save()

class Sale(models.Model):
    remission = models.ForeignKey(Remission, on_delete=models.PROTECT, related_name='sales')
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))])
    tax = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.00'))])
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def total(self):
        return self.subtotal + self.tax

class CreditAssignment(models.Model):
    remission = models.ForeignKey(Remission, on_delete=models.PROTECT, related_name='credits')
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    reason = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
