import base64
import json
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .models import SkinItem, SkinOrder, SupportMessage, SupportTicket, UserBan, UserProfile

PREMIUM_PRICE = Decimal('299.00')


def _get_or_create_profile(user):
    profile, _ = UserProfile.objects.get_or_create(
        user=user,
        defaults={'balance': Decimal('0.00')},
    )
    if user.is_staff and profile.balance != Decimal('0.00'):
        profile.balance = Decimal('0.00')
        profile.save(update_fields=['balance'])
    return profile


def _active_ban_for_username(username):
    if not username:
        return None
    for ban in UserBan.objects.filter(username__iexact=username).order_by('-created_at'):
        if ban.is_active():
            return ban
    return None


def _get_or_create_ticket(user):
    ticket = (
        SupportTicket.objects.filter(user=user)
        .exclude(status='resolved')
        .order_by('-updated_at')
        .first()
    )
    if ticket is None:
        ticket = SupportTicket.objects.create(
            user=user,
            problem='Обращение в поддержку',
            status='waiting',
        )
        SupportMessage.objects.create(
            ticket=ticket,
            sender='bot',
            text='Поддержка SkinStar на связи. Опиши проблему — администратор увидит её в панели.',
        )
    return ticket


def _decode_cropped_image(data_url, filename):
    if not data_url or not data_url.startswith('data:image/'):
        return None
    header, encoded = data_url.split(',', 1)
    ext = 'png' if 'png' in header else 'jpg'
    return ContentFile(base64.b64decode(encoded), name=f'{filename}.{ext}')


def login_view(request):
    if request.user.is_authenticated:
        return redirect('staff_panel' if request.user.is_staff else 'market')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if not username or not password:
            messages.error(request, 'Введите логин и пароль.')
            return render(request, 'login.html', {'username': username})

        active_ban = _active_ban_for_username(username)
        if active_ban:
            messages.error(request, f'Аккаунт заблокирован: {active_ban.reason}')
            return render(request, 'login.html', {'username': username})

        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            messages.error(request, 'Неверный логин или пароль.')
            return render(request, 'login.html', {'username': username})

        login(request, user)
        profile = _get_or_create_profile(user)
        profile.last_seen = timezone.now()
        profile.save(update_fields=['last_seen'])
        request.session['skinstar_lang'] = profile.language

        next_url = request.POST.get('next') or request.GET.get('next')
        if next_url and next_url.startswith('/'):
            return redirect(next_url)
        return redirect('staff_panel' if user.is_staff else 'market')

    return render(request, 'login.html')


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из аккаунта.')
    return redirect('login')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('staff_panel' if request.user.is_staff else 'market')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')

        if not username or not password:
            messages.error(request, 'Укажи логин и пароль.')
            return render(request, 'register.html', {'username': username, 'email': email})

        if password != password2:
            messages.error(request, 'Пароли не совпадают.')
            return render(request, 'register.html', {'username': username, 'email': email})

        if User.objects.filter(username__iexact=username).exists():
            messages.error(request, 'Такой логин уже занят.')
            return render(request, 'register.html', {'username': username, 'email': email})

        user = User.objects.create_user(username=username, email=email, password=password)
        UserProfile.objects.create(user=user, balance=Decimal('0.00'))
        login(request, user)
        messages.success(request, 'Аккаунт создан. Баланс: 0.00 ₽.')
        return redirect('market')

    return render(request, 'register.html')


def market_view(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('staff_panel')

    game = request.GET.get('game', '').strip()
    rarity = request.GET.get('rarity', '').strip()
    query = request.GET.get('q', '').strip()

    skins = SkinItem.objects.filter(is_listed=True).order_by('-created_at')
    if game and game != 'ALL':
        skins = skins.filter(game=game)
    if rarity and rarity != 'ALL':
        skins = skins.filter(rarity=rarity)
    if query:
        skins = skins.filter(Q(title__icontains=query) | Q(game__icontains=query))

    profile = _get_or_create_profile(request.user) if request.user.is_authenticated else None
    return render(
        request,
        'market.html',
        {
            'skins': skins,
            'selected_game': game or 'ALL',
            'selected_rarity': rarity or 'ALL',
            'search_query': query,
            'profile': profile,
            'games': ['ALL', 'CS2', 'Dota 2', 'Rust', 'VALORANT'],
            'rarities': ['ALL', 'covert', 'classified', 'restricted', 'arcana'],
        },
    )


def skin_detail_view(request, skin_id):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('staff_panel')

    skin = get_object_or_404(SkinItem, pk=skin_id)
    orders = skin.orders.select_related('buyer', 'seller').order_by('-created_at')[:10]
    profile = _get_or_create_profile(request.user) if request.user.is_authenticated else None
    can_buy = (
        request.user.is_authenticated
        and skin.is_listed
        and skin.owner_id != request.user.id
    )
    return render(
        request,
        'skin_detail.html',
        {
            'skin': skin,
            'orders': orders,
            'profile': profile,
            'can_buy': can_buy,
        },
    )


@login_required
@require_POST
def skin_buy_view(request, skin_id):
    if request.user.is_staff:
        return redirect('staff_panel')

    with transaction.atomic():
        skin = get_object_or_404(SkinItem.objects.select_for_update(), pk=skin_id)
        buyer_profile = _get_or_create_profile(request.user)

        if not skin.is_listed:
            messages.error(request, 'Этот лот уже снят с продажи.')
            return redirect('skin_detail', skin_id=skin.id)

        if skin.owner_id == request.user.id:
            messages.warning(request, 'Нельзя купить собственный скин.')
            return redirect('skin_detail', skin_id=skin.id)

        if buyer_profile.balance < skin.price:
            messages.error(request, 'Недостаточно средств на балансе.')
            return redirect('skin_detail', skin_id=skin.id)

        previous_owner = skin.owner
        buyer_profile.balance -= skin.price
        buyer_profile.save(update_fields=['balance'])

        if previous_owner and previous_owner.id != request.user.id and not previous_owner.is_staff:
            seller_profile = _get_or_create_profile(previous_owner)
            seller_profile.balance += skin.price
            seller_profile.save(update_fields=['balance'])

        skin.owner = request.user
        skin.seller = None
        skin.is_listed = False
        skin.save(update_fields=['owner', 'seller', 'is_listed'])

        SkinOrder.objects.create(
            skin=skin,
            buyer=request.user,
            seller=previous_owner,
            price=skin.price,
        )

    messages.success(request, f'Скин «{skin.title}» добавлен в ваш инвентарь.')
    return redirect('inventory')


@login_required
def skin_create_view(request):
    if request.user.is_staff:
        return redirect('staff_panel')

    profile = _get_or_create_profile(request.user)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        game = request.POST.get('game', 'CS2').strip()
        rarity = request.POST.get('rarity', 'covert').strip()
        wear = request.POST.get('wear', 'FN').strip()
        accent_color = '#ffffff'
        image = request.FILES.get('image')

        try:
            float_value = Decimal(request.POST.get('float_value', '0.0150').replace(',', '.'))
            price = Decimal(request.POST.get('price', '0').replace(',', '.'))
        except InvalidOperation:
            messages.error(request, 'Проверь формат цены и float.')
            return render(request, 'skin_create.html', {'profile': profile})

        if not title or price <= 0:
            messages.error(request, 'Укажи название и цену больше нуля.')
            return render(request, 'skin_create.html', {'profile': profile})

        skin = SkinItem.objects.create(
            title=title,
            game=game,
            rarity=rarity,
            wear=wear,
            float_value=float_value,
            price=price,
            accent_color=accent_color,
            image=image,
            seller=request.user,
            owner=request.user,
            is_listed=True,
        )
        messages.success(request, f'Лот «{skin.title}» выставлен на маркет.')
        return redirect('skin_detail', skin_id=skin.id)

    return render(request, 'skin_create.html', {'profile': profile})


@login_required
def inventory_view(request):
    if request.user.is_staff:
        return redirect('staff_panel')

    profile = _get_or_create_profile(request.user)
    skins = SkinItem.objects.filter(owner=request.user).order_by('-created_at')
    orders = SkinOrder.objects.filter(Q(buyer=request.user) | Q(seller=request.user)).select_related('skin').order_by('-created_at')[:15]
    return render(request, 'inventory.html', {'profile': profile, 'skins': skins, 'orders': orders})


@login_required
@require_POST
def skin_sell_view(request, skin_id):
    if request.user.is_staff:
        return redirect('staff_panel')

    skin = get_object_or_404(SkinItem, pk=skin_id, owner=request.user)
    raw_price = (request.POST.get('price') or '').replace(' ', '').replace(',', '.')
    try:
        price = Decimal(raw_price)
    except InvalidOperation:
        messages.error(request, 'Некорректная цена.')
        return redirect('inventory')

    if price <= 0:
        messages.error(request, 'Цена должна быть больше нуля.')
        return redirect('inventory')

    skin.price = price
    skin.seller = request.user
    skin.is_listed = True
    skin.save(update_fields=['price', 'seller', 'is_listed'])
    messages.success(request, f'«{skin.title}» выставлен на продажу за {price} ₽.')
    return redirect('market')


@login_required
@require_POST
def wallet_topup_view(request):
    if request.user.is_staff:
        return redirect('staff_panel')

    profile = _get_or_create_profile(request.user)
    raw = (request.POST.get('amount') or '').replace(' ', '').replace(',', '.')
    try:
        amount = Decimal(raw)
    except InvalidOperation:
        messages.error(request, 'Некорректная сумма.')
        return redirect('inventory')

    if amount < Decimal('50') or amount > Decimal('500000'):
        messages.error(request, 'Сумма должна быть от 50 до 500 000 ₽.')
        return redirect('inventory')

    profile.balance += amount
    profile.save(update_fields=['balance'])
    messages.success(request, f'Баланс пополнен на +{amount} ₽.')
    return redirect(request.POST.get('next') or 'inventory')


@login_required
def profile_view(request):
    profile = _get_or_create_profile(request.user)
    if request.method == 'POST':
        profile.description = request.POST.get('description', '').strip()

        cropped_avatar = _decode_cropped_image(request.POST.get('cropped_avatar'), f'avatar_{request.user.id}')
        cropped_bg = _decode_cropped_image(request.POST.get('cropped_bg'), f'bg_{request.user.id}')

        if cropped_avatar:
            profile.avatar = cropped_avatar
        elif request.FILES.get('avatar'):
            profile.avatar = request.FILES['avatar']

        if cropped_bg:
            profile.bg_image = cropped_bg
        elif request.FILES.get('bg_image'):
            profile.bg_image = request.FILES['bg_image']

        profile.save()
        messages.success(request, 'Профиль обновлён.')
        return redirect('profile')

    owned_count = SkinItem.objects.filter(owner=request.user).count()
    orders_count = SkinOrder.objects.filter(buyer=request.user).count()
    return render(
        request,
        'profile.html',
        {
            'profile': profile,
            'owned_count': owned_count,
            'orders_count': orders_count,
            'premium_price': PREMIUM_PRICE,
        },
    )


@login_required
@require_POST
def buy_premium_view(request):
    if request.user.is_staff:
        return redirect('staff_panel')

    with transaction.atomic():
        profile = UserProfile.objects.select_for_update().get(user=request.user)
        if profile.is_premium:
            messages.info(request, 'Premium уже активен.')
            return redirect('profile')
        if profile.balance < PREMIUM_PRICE:
            messages.error(request, f'Недостаточно средств. Нужно {PREMIUM_PRICE} ₽.')
            return redirect('profile')
        profile.balance -= PREMIUM_PRICE
        profile.is_premium = True
        profile.save(update_fields=['balance', 'is_premium'])

    messages.success(request, 'Premium активирован.')
    return redirect('profile')


@login_required
def privacy_view(request):
    profile = _get_or_create_profile(request.user)
    if request.method == 'POST':
        profile.show_balance = 'show_balance' in request.POST
        profile.privacy_accepted = 'privacy_accepted' in request.POST
        profile.save(update_fields=['show_balance', 'privacy_accepted'])
        messages.success(request, 'Настройки приватности сохранены.')
        return redirect('privacy')
    return render(request, 'privacy.html', {'profile': profile})


def privacy_policy_view(request):
    profile = _get_or_create_profile(request.user) if request.user.is_authenticated else None
    return render(request, 'privacy_policy.html', {'profile': profile})


@login_required
def settings_view(request):
    profile = _get_or_create_profile(request.user)
    if request.method == 'POST':
        profile.language = request.POST.get('language', 'ru')
        profile.region = request.POST.get('region', 'RU')
        profile.notifications_enabled = 'notifications_enabled' in request.POST
        profile.auto_clear_cache = 'auto_clear_cache' in request.POST
        profile.message_retention = request.POST.get('message_retention', 'never')
        if 'clear_cache' in request.POST:
            profile.cache_percent = 0.0
        profile.save()
        request.session['skinstar_lang'] = profile.language
        messages.success(request, 'Настройки сохранены.')
        return redirect('settings')
    return render(request, 'settings.html', {'profile': profile})


def support_login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is None or not user.is_active:
            messages.error(request, 'Неверные учётные данные.')
            return render(request, 'support_login.html')
        login(request, user)
        return redirect('staff_panel' if user.is_staff else 'support')
    return render(request, 'support_login.html')


@login_required
def support_view(request):
    profile = _get_or_create_profile(request.user)
    if request.user.is_staff:
        tickets = SupportTicket.objects.select_related('user', 'assigned_to').order_by('-updated_at')
        ticket_id = request.GET.get('ticket')
        active_ticket = tickets.filter(pk=ticket_id).first() if ticket_id else tickets.first()
    else:
        active_ticket = _get_or_create_ticket(request.user)
        tickets = SupportTicket.objects.filter(pk=active_ticket.pk)

    chat_messages = (
        list(active_ticket.messages.order_by('created_at'))
        if active_ticket else []
    )
    return render(
        request,
        'support.html',
        {
            'profile': profile,
            'tickets': tickets,
            'active_ticket': active_ticket,
            'chat_messages': chat_messages,
        },
    )


@staff_member_required
def staff_panel_view(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'ban':
            username = request.POST.get('username', '').strip()
            ban_type = request.POST.get('ban_type', 'temp')
            hours = int(request.POST.get('hours') or 24)
            reason = request.POST.get('reason', '').strip() or 'Нарушение правил'
            if username:
                unban_at = None if ban_type == 'permanent' else timezone.now() + timedelta(hours=hours)
                UserBan.objects.create(
                    username=username,
                    ban_type=ban_type,
                    duration_label='Навсегда' if ban_type == 'permanent' else f'{hours} ч',
                    unban_at=unban_at,
                    reason=reason,
                )
                messages.success(request, f'Пользователь {username} заблокирован.')
        elif action == 'unban':
            UserBan.objects.filter(pk=request.POST.get('ban_id')).delete()
            messages.success(request, 'Блокировка снята.')
        return redirect('staff_panel')

    tickets = SupportTicket.objects.select_related('user', 'assigned_to').order_by('-updated_at')
    bans = UserBan.objects.order_by('-created_at')[:30]
    users = User.objects.filter(is_staff=False).order_by('username')[:100]
    return render(request, 'staff_panel.html', {'tickets': tickets, 'bans': bans, 'users': users})


@staff_member_required
@require_POST
def ticket_status_view(request, ticket_id):
    ticket = get_object_or_404(SupportTicket, pk=ticket_id)
    new_status = (request.POST.get('status') or '').strip()
    valid_statuses = {'waiting', 'assigned', 'needs_help', 'resolved'}
    if hasattr(SupportTicket, 'STATUS_CHOICES'):
        valid_statuses.update(choice[0] for choice in SupportTicket.STATUS_CHOICES)

    if new_status in valid_statuses:
        ticket.status = new_status
        if new_status in {'assigned', 'needs_help'} and ticket.assigned_to is None:
            ticket.assigned_to = request.user
        update_fields = ['status', 'assigned_to']
        if any(f.name == 'updated_at' for f in SupportTicket._meta.fields):
            update_fields.append('updated_at')
        ticket.save(update_fields=update_fields)
        messages.success(request, f'Статус обращения #{ticket.id} обновлён.')

    next_url = (request.POST.get('next') or '').strip()
    if next_url.startswith('/'):
        return redirect(next_url)
    return redirect('staff_panel')


@login_required
@require_GET
def support_messages_api(request, ticket_id):
    ticket = get_object_or_404(SupportTicket, pk=ticket_id)
    if not request.user.is_staff and ticket.user_id != request.user.id:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    items = [
        {
            'id': msg.id,
            'sender': msg.sender,
            'text': msg.text,
            'created_at': timezone.localtime(msg.created_at).strftime('%H:%M'),
        }
        for msg in ticket.messages.order_by('created_at')
    ]
    return JsonResponse(
        {'messages': items, 'status': ticket.status},
        json_dumps_params={'ensure_ascii': False},
    )


@login_required
@require_POST
def support_send_api(request, ticket_id):
    ticket = get_object_or_404(SupportTicket, pk=ticket_id)
    if not request.user.is_staff and ticket.user_id != request.user.id:
        return JsonResponse({'error': 'Forbidden'}, status=403)

    text = (request.POST.get('text') or '').strip()
    if not text and request.body:
        try:
            payload = json.loads(request.body.decode('utf-8'))
            text = (payload.get('text') or '').strip()
        except (ValueError, UnicodeDecodeError):
            text = ''

    if not text:
        return JsonResponse(
            {'error': 'Пустое сообщение'},
            status=400,
            json_dumps_params={'ensure_ascii': False},
        )

    sender = 'admin' if request.user.is_staff else 'user'
    msg = SupportMessage.objects.create(ticket=ticket, sender=sender, text=text)

    if sender == 'user':
        ticket.status = 'waiting'
        ticket.save(update_fields=['status', 'updated_at'])
    else:
        ticket.status = 'assigned'
        ticket.assigned_to = request.user
        ticket.save(update_fields=['status', 'assigned_to', 'updated_at'])

    return JsonResponse(
        {
            'id': msg.id,
            'sender': msg.sender,
            'text': msg.text,
            'created_at': timezone.localtime(msg.created_at).strftime('%H:%M'),
        },
        status=201,
        json_dumps_params={'ensure_ascii': False},
    )