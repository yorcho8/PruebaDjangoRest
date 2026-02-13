# core/management/commands/seed.py
import random
from decimal import Decimal
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import Customer, Order, Remission, Sale, CreditAssignment

class Command(BaseCommand):
    help = 'Puebla '

    def handle(self, *args, **kwargs):
        self.stdout.write('Limpiando datos existentes...')
        CreditAssignment.objects.all().delete()
        Sale.objects.all().delete()
        Remission.objects.all().delete()
        Order.objects.all().delete()
        Customer.objects.all().delete()

        # Lista de usuarios
        cantantes = [
            "Shakira", "Ricky Martin", "Thalia", "Alejandro Sanz",
            "Enrique Iglesias", "Paulina Rubio", "Juanes", "Gloria Estefan",
            "Luis Fonsi", "Daddy Yankee", "Maluma", "Karol G",
            "J Balvin", "Ozuna", "Bad Bunny", "Anuel AA",
            "Natti Natasha", "Becky G", "Camila Cabello", "Selena Gomez"
        ]
        # Tomamos una muestra de 8 cantantes para los clientes
        seleccionados = random.sample(cantantes, min(8, len(cantantes)))
        customers = []
        for i, nombre in enumerate(seleccionados):
            c = Customer.objects.create(
                name=nombre,
                email=f"{nombre.replace(' ', '').lower()}@fanmail.com",
                is_active=random.choice([True, True, False])
            )
            customers.append(c)
            self.stdout.write(f'Cliente: {c.name}')

        # Crear ordenes
        orders = []
        for customer in customers:
            for j in range(random.randint(1, 3)):  # 1 a 3 ordenes por cliente
                folio = f"ORD-{customer.id}-{j+1}"
                order = Order.objects.create(customer=customer, folio=folio)
                orders.append(order)
                self.stdout.write(f'Orden : {order.folio} para {customer.name}')

        # Crear remisiones
        remissions = []
        for order in orders:
            for k in range(random.randint(1, 2)):  # 1 a 2 remisiones por orden
                folio = f"REM-{order.id}-{k+1}"
                remission = Remission.objects.create(order=order, folio=folio, status='open')
                remissions.append(remission)
                self.stdout.write(f'Remision : {remission.folio} para orden {order.folio}')

        # Crear ventas 
        now = timezone.now()
        for remission in remissions:
            if random.random() < 0.8:  # 80% de remisiones con ventas
                num_ventas = random.randint(1, 4)
                for _ in range(num_ventas):
                    subtotal = Decimal(random.randint(100, 5000))
                    tax = subtotal * Decimal('0.16')
                    dias_atras = random.randint(0, 7)
                    created = now - timedelta(days=dias_atras)
                    sale = Sale.objects.create(
                        remission=remission,
                        subtotal=subtotal,
                        tax=tax
                    )
                    sale.created_at = created
                    sale.save()
                    self.stdout.write(f'Venta : {sale.id} por ${subtotal} + ${tax} fecha {created.date()}')

        # Crear creditos 
        for remission in remissions:
            if remission.sales.exists() and random.random() < 0.6:
                num_creditos = random.randint(1, 2)
                total_ventas = sum(s.subtotal + s.tax for s in remission.sales.all())
                for _ in range(num_creditos):
                    max_credito = total_ventas * Decimal('0.5')
                    if max_credito > Decimal('500'):
                        max_credito = Decimal('500')
                    if max_credito < Decimal('10'):
                        continue
                    monto_float = random.uniform(10, float(max_credito))
                    amount = Decimal(str(round(monto_float, 2)))
                    razones = [
                        "Devolucion de entrada",
                        "Descuento por fancito",
                        "Cancelacion de concierto",
                        "Promocion especial",
                        "Garantia de disco"
                    ]
                    CreditAssignment.objects.create(
                        remission=remission,
                        amount=amount,
                        reason=random.choice(razones)
                    )
                    self.stdout.write(f'Credito : ${amount} para remision {remission.folio}')

        self.stdout.write(self.style.SUCCESS('Datos de prueba insertados correctamente.'))