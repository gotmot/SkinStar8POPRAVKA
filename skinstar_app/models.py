from django.conf import settings
from django.db import models
from django.utils import timezone


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    description = models.TextField(blank=True, default='Люблю скины и коллекционировать редкие предметы.')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bg_image = models.ImageField(upload_to='backgrounds/', blank=True, null=True)
    is_premium = models.BooleanField(default=False)
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=12450)
    show_balance = models.BooleanField(default=True)
    privacy_accepted = models.BooleanField(default=False)
    language = models.CharField(max_length=8, default='ru')
    region = models.CharField(max_length=8, default='RU')
    notifications_enabled = models.BooleanField(default=True)
    auto_clear_cache = models.BooleanField(default=False)
    message_retention = models.CharField(
        max_length=8,
        choices=[('never', 'Никогда'), ('24h', '24 часа'), ('7d', '7 дней')],
        default='never',
    )
    cache_percent = models.FloatField(default=38.0)
    last_seen = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.user.username


class UserBan(models.Model):
    BAN_TYPES = [('temp', 'Временная'), ('permanent', 'Навсегда')]
    username = models.CharField(max_length=150, db_index=True)
    ban_type = models.CharField(max_length=16, choices=BAN_TYPES, default='temp')
    duration_label = models.CharField(max_length=32, default='1 час')
    unban_at = models.DateTimeField(blank=True, null=True)
    reason = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def is_active(self):
        if self.ban_type == 'permanent':
            return True
        return self.unban_at is not None and self.unban_at > timezone.now()

    def __str__(self):
        return f'{self.username} ({self.ban_type})'


class SupportTicket(models.Model):
    STATUS_CHOICES = [
        ('urgent', 'Срочно'),
        ('waiting', 'Ожидает'),
        ('assigned', 'В работе'),
        ('resolved', 'Решён'),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='tickets')
    problem = models.CharField(max_length=255)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default='waiting')
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='assigned_tickets',
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f'#{self.id} {self.user.username}'


class SupportMessage(models.Model):
    SENDER_CHOICES = [('user', 'User'), ('bot', 'Bot'), ('admin', 'Admin')]
    ticket = models.ForeignKey(SupportTicket, on_delete=models.CASCADE, related_name='messages')
    sender = models.CharField(max_length=16, choices=SENDER_CHOICES)
    text = models.TextField()
    is_spam = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.sender}: {self.text[:30]}'


class SkinItem(models.Model):
    GAME_CHOICES = [
        ('CS2', 'CS2'),
        ('Dota 2', 'Dota 2'),
        ('Rust', 'Rust'),
        ('VALORANT', 'VALORANT'),
    ]
    RARITY_CHOICES = [
        ('covert', 'Тайное'),
        ('classified', 'Засекреченное'),
        ('restricted', 'Запрещённое'),
        ('arcana', 'Arcana'),
    ]
    WEAR_CHOICES = [
        ('FN', 'Factory New'),
        ('MW', 'Minimal Wear'),
        ('FT', 'Field-Tested'),
        ('WW', 'Well-Worn'),
        ('BS', 'Battle-Scarred'),
    ]

    title = models.CharField(max_length=140)
    game = models.CharField(max_length=24, choices=GAME_CHOICES, default='CS2')
    rarity = models.CharField(max_length=24, choices=RARITY_CHOICES, default='covert')
    wear = models.CharField(max_length=8, choices=WEAR_CHOICES, default='FN')
    float_value = models.DecimalField(max_digits=6, decimal_places=4, default=0.0150)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    accent_color = models.CharField(max_length=16, default='#4f8cff')
    image = models.ImageField(upload_to='skins/', blank=True, null=True)
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='listed_skins',
    )
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='owned_skins',
    )
    is_listed = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.title} ({self.game})'


class SkinOrder(models.Model):
    skin = models.ForeignKey(SkinItem, on_delete=models.CASCADE, related_name='orders')
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='skin_orders')
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='skin_sales',
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Заказ #{self.id}: {self.skin.title} за {self.price}'
