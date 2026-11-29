from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
from core.models import Profile, Supplier, Medicine, Batch

class Command(BaseCommand):
    help='Create demo role accounts, suppliers and sample medicine inventory.'
    def handle(self,*args,**kwargs):
        accounts=[('admin','Admin@12345','admin','Ananya Verma'),('manager','Manager@12345','manager','Vikram Rao'),('pharmacist','Pharma@12345','pharmacist','Ramesh Sharma'),('customer','Customer@12345','customer','ABC Customer')]
        for username,password,role,name in accounts:
            user,created=User.objects.get_or_create(username=username,defaults={'first_name':name})
            if created:user.set_password(password);user.save()
            Profile.objects.update_or_create(user=user,defaults={'role':role})
        suppliers=[('Dr. Reddy Wholesale','9876543210'),('Cipla Distributors','9876543211'),('Sun Pharma Agencies','9876543212')]
        sup=[]
        for name,phone in suppliers:sup.append(Supplier.objects.get_or_create(name=name,defaults={'phone':phone})[0])
        rows=[('Dolo 650 mg','Paracetamol IP 650mg','BCH-2026',0,30,'45','2027-10-31'),('Paracetamol 500 mg','Paracetamol IP 500mg','PCM-2026A',1,57,'30','2027-10-05'),('Amoxicillin 250 mg','Amoxicillin Trihydrate 250mg','AMX-109B',2,39,'65','2027-06-17'),('Cetirizine 10 mg','Cetirizine Hydrochloride 10mg','CTZ-884C',0,110,'22','2027-12-24'),('Pantoprazole 40 mg','Pantoprazole Sodium 40mg','PNT-441D',1,8,'95','2027-05-18'),('Azithromycin 500 mg','Azithromycin Dihydrate 500mg','AZT-019X',2,24,'120','2026-10-25'),('Metformin 500 mg','Metformin Hydrochloride SR 500mg','MTF-512E',0,9,'48','2027-09-05')]
        for name,comp,batch,si,qty,price,expiry in rows:
            med,_=Medicine.objects.get_or_create(name=name,defaults={'composition':comp,'reorder_level':15})
            Batch.objects.get_or_create(batch_number=batch,defaults={'medicine':med,'supplier':sup[si],'expiry_date':expiry,'quantity':qty,'purchase_price':Decimal(price)*Decimal('.7'),'selling_price':Decimal(price)})
        self.stdout.write(self.style.SUCCESS('Demo data ready. Demo users: admin, manager, pharmacist, customer.'))
