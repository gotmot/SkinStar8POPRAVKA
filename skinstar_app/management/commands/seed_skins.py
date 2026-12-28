from decimal import Decimal
from django.core.management.base import BaseCommand
from skinstar_app.models import SkinItem

DEMO_SKINS = [
    {
        'title': 'AK-47 | Slate (StatTrak)',
        'game': 'CS2',
        'rarity': 'restricted',
        'wear': 'FN',
        'float_value': Decimal('0.0310'),
        'price': Decimal('2450.00'),
        'accent_color': '#64748b',
    },
    {
        'title': 'AWP | Printstream',
        'game': 'CS2',
        'rarity': 'covert',
        'wear': 'MW',
        'float_value': Decimal('0.0812'),
        'price': Decimal('8900.00'),
        'accent_color': '#e2e8f0',
    },
    {
        'title': 'Butterfly Knife | Doppler Phase 2',
        'game': 'CS2',
        'rarity': 'covert',
        'wear': 'FN',
        'float_value': Decimal('0.0094'),
        'price': Decimal('11400.00'),
        'accent_color': '#ec4899',
    },
    {
        'title': 'M4A1-S | Printstream',
        'game': 'CS2',
        'rarity': 'covert',
        'wear': 'FT',
        'float_value': Decimal('0.2140'),
        'price': Decimal('5300.00'),
        'accent_color': '#38bdf8',
    },
    {
        'title': 'Bladeform Legacy (Juggernaut)',
        'game': 'Dota 2',
        'rarity': 'arcana',
        'wear': 'FN',
        'float_value': Decimal('0.0100'),
        'price': Decimal('3600.00'),
        'accent_color': '#f59e0b',
    },
    {
        'title': 'Templar Assassin | Crimson Guard',
        'game': 'Dota 2',
        'rarity': 'classified',
        'wear': 'MW',
        'float_value': Decimal('0.0750'),
        'price': Decimal('1980.00'),
        'accent_color': '#ef4444',
    },
    {
        'title': 'Metal Facemask | Neon Night',
        'game': 'Rust',
        'rarity': 'covert',
        'wear': 'MW',
        'float_value': Decimal('0.0920'),
        'price': Decimal('2850.00'),
        'accent_color': '#8b5cf6',
    },
    {
        'title': 'Reaver Vandal',
        'game': 'VALORANT',
        'rarity': 'covert',
        'wear': 'FN',
        'float_value': Decimal('0.0200'),
        'price': Decimal('4150.00'),
        'accent_color': '#a855f7',
    },
]


class Command(BaseCommand):
    help = 'Создаёт стартовые лоты скинов для маркетплейса SkinStar'

    def handle(self, *args, **options):
        created_count = 0
        for item in DEMO_SKINS:
            _, created = SkinItem.objects.get_or_create(
                title=item['title'],
                defaults={**item, 'is_listed': True},
            )
            if created:
                created_count += 1
        self.stdout.write(self.style.SUCCESS(f'Добавлено лотов: {created_count}'))