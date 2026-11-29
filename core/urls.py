from django.urls import path
from . import views
urlpatterns=[
 path('',views.login_view,name='login'),path('login/',views.login_view,name='login'),path('register/',views.register_view,name='register'),path('logout/',views.logout_view,name='logout'),path('dashboard/',views.dashboard,name='dashboard'),
 path('admin-panel/',views.admin_dashboard,name='admin_dashboard'),path('manager/',views.manager_dashboard,name='manager_dashboard'),path('pharmacist/',views.pharmacist_dashboard,name='pharmacist_dashboard'),path('customer/',views.customer_dashboard,name='customer_dashboard'),
 path('billing/create/',views.create_bill,name='create_bill'),path('billing/<int:pk>/',views.bill_detail,name='bill_detail'),path('returns/process/',views.process_return,name='process_return'),path('reminders/add/',views.add_reminder,name='add_reminder'),path('reports/',views.reports,name='reports'),
]
