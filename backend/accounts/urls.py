from django.urls import path
from .views import (
    RegisterView, MeView, UserListView, UserDetailView, StaffMembersView,
    ChangePasswordView, UserAccountActionView, AuditLogListView,
    AccountInventoryExportView, GovernanceOverviewView
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='account-register'),
    path('me/', MeView.as_view(), name='account-me'),
    path('me/password/', ChangePasswordView.as_view(), name='account-change-password'),
    path('staff/', StaffMembersView.as_view(), name='account-staff'),

    # --- Technical Administrator account management ---
    path('users/', UserListView.as_view(), name='account-list'),
    path('users/<int:pk>/', UserDetailView.as_view(), name='account-detail'),
    path('users/<int:pk>/action/', UserAccountActionView.as_view(), name='account-action'),
    path('users/inventory/export/', AccountInventoryExportView.as_view(), name='account-inventory-export'),
    path('audit-logs/', AuditLogListView.as_view(), name='account-audit-logs'),
    path('admin-overview/', GovernanceOverviewView.as_view(), name='account-admin-overview'),
]
