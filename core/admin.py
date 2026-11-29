from django.contrib import admin
from .models import Profile, Supplier, Medicine, Batch, Purchase, Sale, SaleItem, SalesReturn, RefillReminder
admin.site.register(Profile)
admin.site.register(Supplier)
admin.site.register(Medicine)
admin.site.register(Batch)
admin.site.register(Purchase)
admin.site.register(Sale)
admin.site.register(SaleItem)
admin.site.register(SalesReturn)
admin.site.register(RefillReminder)
