from decimal import Decimal, InvalidOperation
from datetime import date, timedelta
from functools import wraps
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Sum, Count
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.crypto import get_random_string
from .models import Profile, Supplier, Medicine, Batch, Purchase, Sale, SaleItem, SalesReturn, RefillReminder


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated: return redirect('login')
            role = getattr(getattr(request.user, 'profile', None), 'role', '')
            if role not in roles: return HttpResponseForbidden('You do not have permission to access this page.')
            return view(request, *args, **kwargs)
        return wrapped
    return decorator

def user_role(user): return getattr(getattr(user, 'profile', None), 'role', 'customer')

def login_view(request):
    if request.user.is_authenticated: return redirect('dashboard')
    if request.method == 'POST':
        username=request.POST.get('username','').strip(); password=request.POST.get('password','')
        user=authenticate(request, username=username, password=password)
        if user:
            login(request,user); return redirect('dashboard')
        messages.error(request,'Incorrect username or password. Please try again.')
    return render(request,'core/login.html')

def register_view(request):
    if request.method == 'POST':
        username=request.POST.get('username','').strip(); email=request.POST.get('email','').strip(); password=request.POST.get('password','')
        if not username or not password: messages.error(request,'Username and password are required.')
        elif User.objects.filter(username=username).exists(): messages.error(request,'That username is already taken.')
        else:
            user=User.objects.create_user(username=username,email=email,password=password,first_name=request.POST.get('name','').strip())
            Profile.objects.create(user=user,role='customer',phone=request.POST.get('phone',''))
            login(request,user); messages.success(request,'Your customer account has been created.'); return redirect('dashboard')
    return render(request,'core/register.html')

def logout_view(request): logout(request); return redirect('login')

@login_required
def dashboard(request):
    role=user_role(request.user)
    if role=='admin': return redirect('admin_dashboard')
    if role=='manager': return redirect('manager_dashboard')
    if role=='pharmacist': return redirect('pharmacist_dashboard')
    return redirect('customer_dashboard')

@role_required('admin')
def admin_dashboard(request):
    if request.method=='POST':
        action=request.POST.get('action')
        try:
            if action=='medicine':
                medicine=Medicine.objects.create(name=request.POST['name'],composition=request.POST['composition'],category=request.POST.get('category',''),manufacturer=request.POST.get('manufacturer',''),reorder_level=int(request.POST.get('reorder_level',15)),gst_percent=Decimal(request.POST.get('gst_percent','5')),prescription_required=request.POST.get('prescription_required')=='on')
                supplier=get_object_or_404(Supplier,pk=request.POST['supplier'])
                Batch.objects.create(medicine=medicine,batch_number=request.POST['batch_number'],supplier=supplier,expiry_date=request.POST['expiry_date'],quantity=int(request.POST['quantity']),purchase_price=Decimal(request.POST.get('purchase_price','0')),selling_price=Decimal(request.POST['selling_price']))
                messages.success(request,'Medicine and opening batch added successfully.')
            elif action=='supplier':
                Supplier.objects.create(name=request.POST['name'],contact_person=request.POST.get('contact_person',''),phone=request.POST['phone'],email=request.POST.get('email',''),address=request.POST.get('address',''))
                messages.success(request,'Supplier added successfully.')
            elif action=='purchase':
                supplier=get_object_or_404(Supplier,pk=request.POST['supplier'])
                medicine=get_object_or_404(Medicine,pk=request.POST['medicine'])
                qty=int(request.POST['quantity']); purchase_price=Decimal(request.POST['purchase_price']); selling_price=Decimal(request.POST['selling_price'])
                purchase=Purchase.objects.create(supplier=supplier,invoice_number=request.POST['invoice_number'],purchase_date=request.POST['purchase_date'],total_amount=purchase_price*qty,notes=request.POST.get('notes',''),created_by=request.user)
                Batch.objects.create(medicine=medicine,batch_number=request.POST['batch_number'],supplier=supplier,expiry_date=request.POST['expiry_date'],quantity=qty,purchase_price=purchase_price,selling_price=selling_price)
                messages.success(request,f'Purchase {purchase.invoice_number} recorded and stock added.')
            elif action=='user':
                username=request.POST['username'].strip(); role=request.POST['role']
                if User.objects.filter(username=username).exists(): raise ValueError('Username already exists.')
                u=User.objects.create_user(username=username,password=request.POST['password'],email=request.POST.get('email',''),first_name=request.POST.get('name',''))
                Profile.objects.create(user=u,role=role,phone=request.POST.get('phone',''))
                messages.success(request,'User account created.')
            elif action=='delete_medicine':
                Medicine.objects.filter(pk=request.POST['medicine_id']).update(is_active=False); messages.success(request,'Medicine archived.')
        except (KeyError, ValueError, InvalidOperation, Supplier.DoesNotExist) as exc: messages.error(request,f'Could not save: {exc}')
    context={'medicines':Medicine.objects.filter(is_active=True).prefetch_related('batches'),'suppliers':Supplier.objects.all(),'purchasable_medicines':Medicine.objects.filter(is_active=True),'purchases':Purchase.objects.select_related('supplier').order_by('-created_at')[:10],'users':User.objects.select_related('profile').all().order_by('-date_joined')[:30], 'medicine_count':Medicine.objects.filter(is_active=True).count(),'supplier_count':Supplier.objects.count(),'user_count':User.objects.count(),'low_stock':Medicine.objects.filter(is_active=True)}
    return render(request,'core/admin_dashboard.html',context)

@role_required('manager')
def manager_dashboard(request):
    today=timezone.localdate(); month_start=today.replace(day=1)
    sales=Sale.objects.filter(status='Paid')
    month_sales=sales.filter(created_at__date__gte=month_start)
    revenue=month_sales.aggregate(v=Sum('net_amount'))['v'] or Decimal('0')
    gst=month_sales.aggregate(v=Sum('gst_amount'))['v'] or Decimal('0')
    low_batches=Batch.objects.filter(is_active=True,quantity__lte=15,expiry_date__gte=today).select_related('medicine','supplier')
    expired=Batch.objects.filter(is_active=True,expiry_date__lt=today).select_related('medicine','supplier')
    daily=[]
    for offset in range(6,-1,-1):
        day=today-timedelta(days=offset); amount=sales.filter(created_at__date=day).aggregate(v=Sum('net_amount'))['v'] or Decimal('0')
        daily.append({'day':day.strftime('%a'),'amount':float(amount)})
    return render(request,'core/manager_dashboard.html',{'revenue':revenue,'gst':gst,'bill_count':month_sales.count(),'low_batches':low_batches,'expired':expired,'recent_sales':sales.select_related('customer').order_by('-created_at')[:10],'daily':daily,'medicine_count':Medicine.objects.filter(is_active=True).count(),'supplier_count':Supplier.objects.count()})

@role_required('pharmacist')
def pharmacist_dashboard(request):
    medicines=Medicine.objects.filter(is_active=True).prefetch_related('batches')
    q=request.GET.get('q','').strip()
    if q: medicines=medicines.filter(name__icontains=q) | medicines.filter(composition__icontains=q)
    batches=Batch.objects.filter(is_active=True).select_related('medicine','supplier').order_by('expiry_date')
    today=timezone.localdate()
    batches=batches.filter(medicine__is_active=True)
    recent=Sale.objects.filter(sold_by=request.user).order_by('-created_at')[:8]
    return render(request,'core/pharmacist_dashboard.html',{'medicines':medicines,'batches':batches,'q':q,'recent_sales':recent,'expired_count':Batch.objects.filter(expiry_date__lt=today,quantity__gt=0).count(),'low_count':Batch.objects.filter(quantity__lte=15,quantity__gt=0,expiry_date__gte=today).count()})

@role_required('pharmacist')
@transaction.atomic
def create_bill(request):
    if request.method!='POST': return redirect('pharmacist_dashboard')
    customer_name=request.POST.get('customer_name','Walk-in Customer').strip() or 'Walk-in Customer'
    customer=None
    customer_username=request.POST.get('customer_username','').strip()
    if customer_username: customer=User.objects.filter(username=customer_username,profile__role='customer').first()
    ids=request.POST.getlist('batch_id'); quantities=request.POST.getlist('quantity')
    if not ids: messages.error(request,'Add at least one medicine to the bill.'); return redirect('pharmacist_dashboard')
    parsed=[]; subtotal=Decimal('0'); gst_total=Decimal('0'); requested={}
    try:
        for batch_id,qty_raw in zip(ids,quantities):
            qty=int(qty_raw)
            if qty<1: raise ValueError('Quantity must be at least one.')
            requested[batch_id]=requested.get(batch_id,0)+qty
        for batch_id,qty in requested.items():
            batch=Batch.objects.select_for_update().select_related('medicine').get(pk=batch_id)
            if batch.expiry_date<timezone.localdate(): raise ValueError(f'{batch.medicine.name} is expired and cannot be sold.')
            if batch.quantity<qty: raise ValueError(f'Insufficient stock for {batch.medicine.name}. Available: {batch.quantity}.')
            base=batch.selling_price*qty; gst=base*batch.medicine.gst_percent/Decimal('100')
            subtotal+=base; gst_total+=gst; parsed.append((batch,qty,base+gst))
    except (Batch.DoesNotExist, ValueError) as exc: messages.error(request,str(exc)); return redirect('pharmacist_dashboard')
    sale=Sale.objects.create(bill_number='MS-'+timezone.now().strftime('%y%m%d')+'-'+get_random_string(5).upper(),customer=customer,customer_name=customer_name,subtotal=subtotal,gst_amount=gst_total,net_amount=subtotal+gst_total,payment_method=request.POST.get('payment_method','Cash'),sold_by=request.user)
    for batch,qty,line_total in parsed:
        SaleItem.objects.create(sale=sale,batch=batch,medicine_name=batch.medicine.name,quantity=qty,unit_price=batch.selling_price,gst_percent=batch.medicine.gst_percent,line_total=line_total)
        batch.quantity-=qty; batch.save(update_fields=['quantity'])
    messages.success(request,f'Bill {sale.bill_number} generated successfully.')
    return redirect('bill_detail',pk=sale.pk)

@role_required('pharmacist')
def bill_detail(request,pk):
    sale=get_object_or_404(Sale.objects.prefetch_related('items'),pk=pk)
    return render(request,'core/bill_detail.html',{'sale':sale})

@role_required('pharmacist')
def process_return(request):
    if request.method=='POST':
        try:
            item=SaleItem.objects.select_related('batch','sale').get(pk=request.POST['item_id'])
            qty=int(request.POST['quantity']); already=item.returns.aggregate(v=Sum('quantity'))['v'] or 0
            if qty<1 or qty>item.quantity-already: raise ValueError('Return quantity exceeds the remaining quantity on this bill.')
            refund=item.unit_price*qty*(Decimal('1')+item.gst_percent/Decimal('100'))
            SalesReturn.objects.create(sale_item=item,quantity=qty,reason=request.POST.get('reason','Customer return'),refund_amount=refund,processed_by=request.user)
            item.batch.quantity+=qty; item.batch.save(update_fields=['quantity'])
            messages.success(request,'Return processed and stock updated.')
        except (SaleItem.DoesNotExist,ValueError,KeyError) as exc: messages.error(request,str(exc))
    return redirect('pharmacist_dashboard')

@role_required('customer')
def customer_dashboard(request):
    q=request.GET.get('q','').strip(); medicines=Medicine.objects.filter(is_active=True)
    if q: medicines=medicines.filter(name__icontains=q) | medicines.filter(composition__icontains=q)
    bills=Sale.objects.filter(customer=request.user).order_by('-created_at')
    reminders=RefillReminder.objects.filter(customer=request.user).order_by('reminder_date')
    return render(request,'core/customer_dashboard.html',{'medicines':medicines,'q':q,'bills':bills,'reminders':reminders,'today':timezone.localdate()})

@role_required('customer')
def add_reminder(request):
    if request.method=='POST':
        RefillReminder.objects.create(customer=request.user,medicine_name=request.POST['medicine_name'],reminder_date=request.POST['reminder_date'],notes=request.POST.get('notes',''))
        messages.success(request,'Refill reminder saved.')
    return redirect('customer_dashboard')

@login_required
def reports(request):
    if user_role(request.user) not in ('manager','admin','pharmacist'): return HttpResponseForbidden('Access denied.')
    sales=Sale.objects.filter(status='Paid').order_by('-created_at')
    return render(request,'core/reports.html',{'sales':sales[:100],'total':sales.aggregate(v=Sum('net_amount'))['v'] or 0,'gst':sales.aggregate(v=Sum('gst_amount'))['v'] or 0})
