from rest_framework import serializers
from .models import Customer, Order, Remission, Sale, CreditAssignment

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = '__all__'

class OrderSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    class Meta:
        model = Order
        fields = '__all__'

class SaleSerializer(serializers.ModelSerializer):
    total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)
    class Meta:
        model = Sale
        fields = '__all__'

class CreditAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CreditAssignment
        fields = '__all__'

class RemissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Remission
        fields = '__all__'
        read_only_fields = ('status',)  

    class Meta:
        model = Remission
        fields = '__all__'
        read_only_fields = ('status',)  

    def get_total_sales(self, obj):
        return sum(s.subtotal + s.tax for s in obj.sales.all())

    def get_total_credits(self, obj):
        return sum(c.amount for c in obj.credits.all())

    def get_balance(self, obj):
        return self.get_total_sales(obj) - self.get_total_credits(obj)

    def get_sales_count(self, obj):
        return obj.sales.count()