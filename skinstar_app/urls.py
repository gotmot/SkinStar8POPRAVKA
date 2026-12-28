from django.urls import path

from . import views

urlpatterns = [
    path('', views.market_view, name='market'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),

    path('skin/<int:skin_id>/', views.skin_detail_view, name='skin_detail'),
    path('skin/<int:skin_id>/buy/', views.skin_buy_view, name='skin_buy'),
    path('skin/<int:skin_id>/sell/', views.skin_sell_view, name='skin_sell'),
    path('skin/create/', views.skin_create_view, name='skin_create'),

    path('inventory/', views.inventory_view, name='inventory'),
    path('wallet/topup/', views.wallet_topup_view, name='wallet_topup'),

    path('profile/', views.profile_view, name='profile'),
    path('profile/premium/', views.buy_premium_view, name='buy_premium'),
    path('privacy/', views.privacy_view, name='privacy'),
    path('privacy-policy/', views.privacy_policy_view, name='privacy_policy'),
    path('settings/', views.settings_view, name='settings'),

    path('support/', views.support_view, name='support'),
    path('support/login/', views.support_login_view, name='support_login'),
    path('api/support/<int:ticket_id>/messages/', views.support_messages_api, name='support_messages_api'),
    path('api/support/<int:ticket_id>/send/', views.support_send_api, name='support_send_api'),

    path('admin-panel/', views.staff_panel_view, name='staff_panel'),
    path('admin-panel/ticket/<int:ticket_id>/status/', views.ticket_status_view, name='ticket_status'),
]