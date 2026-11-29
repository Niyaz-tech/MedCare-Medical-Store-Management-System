from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from decimal import Decimal

class Profile(models.Model):
    ROLE_CHOICES = [('admin','Administrator'),('manager','Store Manager'),('pharmacist','Pharmacist'),('customer','Customer')]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='customer')
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    def __str__(self): return f'{self.user.username} ({self.role})'

class Supplier(models.Model):
    name = models.CharField(max_length=140)
    contact_person = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class Medicine(models.Model):
    name = models.CharField(max_length=160)
    composition = models.CharField(max_length=200)
    category = models.CharField(max_length=80, blank=True)
    manufacturer = models.CharField(max_length=120, blank=True)
    reorder_level = models.PositiveIntegerField(default=15)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('5.00'))
    prescription_required = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name
    @property
    def total_stock(self): return sum(b.quantity for b in self.batches.filter(is_active=True))
    @property
    def available_stock(self): return sum(b.quantity for b in self.batches.filter(is_active=True, expiry_date__gte=timezone.localdate()))
    @property
    def lowest_price(self):
        batch = self.batches.filter(is_active=True, expiry_date__gte=timezone.localdate(), quantity__gt=0).order_by('selling_price').first()
        return batch.selling_price if batch else None

class Batch(models.Model):
    medicine = models.ForeignKey(Medicine, on_delete=models.CASCADE, related_name='batches')
    batch_number = models.CharField(max_length=60, unique=True)
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT, related_name='batches')
    expiry_date = models.DateField()
    quantity = models.PositiveIntegerField(default=0, help_text='Quantity in strips/units')
    purchase_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    selling_price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering=['expiry_date']
    def __str__(self): return f'{self.medicine.name} / {self.batch_number}'
    @property
    def is_expired(self): return self.expiry_date < timezone.localdate()
    @property
    def is_low_stock(self): return self.quantity <= self.medicine.reorder_level

class Purchase(models.Model):
    supplier = models.ForeignKey(Supplier, on_delete=models.PROTECT)
    invoice_number = models.CharField(max_length=80, unique=True)
    purchase_date = models.DateField(default=timezone.localdate)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.invoice_number

class Sale(models.Model):
    bill_number = models.CharField(max_length=40, unique=True)
    customer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='medical_sales')
    customer_name = models.CharField(max_length=140)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    gst_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    net_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=20, default='Cash')
    status = models.CharField(max_length=20, default='Paid')
    sold_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='processed_sales')
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.bill_number

class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    batch = models.ForeignKey(Batch, on_delete=models.PROTECT)
    medicine_name = models.CharField(max_length=160)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, default=5)
    line_total = models.DecimalField(max_digits=12, decimal_places=2)

class SalesReturn(models.Model):
    sale_item = models.ForeignKey(SaleItem, on_delete=models.PROTECT, related_name='returns')
    quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=240)
    refund_amount = models.DecimalField(max_digits=12, decimal_places=2)
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

class RefillReminder(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='refill_reminders')
    medicine_name = models.CharField(max_length=160)
    reminder_date = models.DateField()
    notes = models.CharField(max_length=240, blank=True)
    is_sent = models.BooleanField(default=False)
