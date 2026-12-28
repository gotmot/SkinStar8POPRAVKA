from .models import UserProfile

TRANSLATIONS = {
    'ru': {
        'market': 'Маркет',
        'inventory': 'Инвентарь',
        'create_lot': 'Выставить лот',
        'support': 'Поддержка',
        'settings': 'Настройки',
        'privacy': 'Приватность',
        'staff_desk': 'Панель админа',
        'login': 'Войти',
        'register': 'Регистрация',
        'logout': 'Выйти',
        'topup': 'Пополнить',
        'balance': 'Баланс',
        'profile': 'Профиль',
        'save': 'Сохранить',
        'send': 'Отправить',
        'buy': 'Купить',
        'sell': 'Продать',
        'no_items': 'Пока пусто.',
    },
    'en': {
        'market': 'Market',
        'inventory': 'Inventory',
        'create_lot': 'List Skin',
        'support': 'Support',
        'settings': 'Settings',
        'privacy': 'Privacy',
        'staff_desk': 'Mod Desk',
        'login': 'Log in',
        'register': 'Sign up',
        'logout': 'Log out',
        'topup': 'Top up',
        'balance': 'Balance',
        'profile': 'Profile',
        'save': 'Save',
        'send': 'Send',
        'buy': 'Buy',
        'sell': 'Sell',
        'no_items': 'Nothing here yet.',
    },
}


def skinstar_context(request):
    profile = None
    lang = 'ru'
    if request.user.is_authenticated:
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        lang = profile.language if profile.language in TRANSLATIONS else 'ru'
    else:
        session_lang = request.session.get('skinstar_lang')
        if session_lang in TRANSLATIONS:
            lang = session_lang

    return {
        'profile': profile,
        'ui_lang': lang,
        't': TRANSLATIONS[lang],
    }