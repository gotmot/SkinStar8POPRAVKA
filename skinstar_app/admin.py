from django.contrib import admin
from .models import (
    SkinItem,
    SkinOrder,
    SupportMessage,
    SupportTicket,
    UserBan,
    UserProfile,
)

admin.site.register(UserProfile)
admin.site.register(UserBan)
admin.site.register(SupportTicket)
admin.site.register(SupportMessage)
admin.site.register(SkinItem)
admin.site.register(SkinOrder)