from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from decimal import Decimal
from datetime import date, timedelta
import random

from stred.models import (
    WorkGroup, BaseProduct, ProductEntry, Dish, DishIngredient,
    Sale, OperatingExpense, Spoilage, Employee, EmployeeShift
)

class Command(BaseCommand):
    help = 'Заполняет БД тестовыми данными для демонстрации'

    def handle(self, *args, **options):
        self.stdout.write("Очистка старых данных...")
        # Очищаем всё, чтобы не было дублей (опционально)
        # Sale.objects.all().delete()
        # Spoilage.objects.all().delete()
        # OperatingExpense.objects.all().delete()
        # EmployeeShift.objects.all().delete()
        # Employee.objects.all().delete()
        # ProductEntry.objects.all().delete()
        # DishIngredient.objects.all().delete()
        # Dish.objects.all().delete()
        # BaseProduct.objects.all().delete()
        # WorkGroup.objects.all().delete()
        # User.objects.filter(username__in=[f'cashier{i}' for i in range(1,7)] + ['admin']).delete()

        self.stdout.write("Создание пользователей...")
        # Администратор (суперпользователь)
        admin = User.objects.create_superuser(username='admin', password='admin', email='admin@example.com')
        
        # Создаём 6 торговых точек
        groups = []
        for i in range(1, 7):
            group = WorkGroup.objects.create(name=f'Точка #{i}')
            groups.append(group)
        
        # Создаём кассиров (по 2 на точку, итого 12) и привязываем к группам
        cashiers = []
        for i in range(1, 13):
            username = f'cashier{i}'
            user = User.objects.create_user(username=username, password='123')
            group = groups[(i-1) % 6]  # распределяем по точкам
            group.members.add(user)
            cashiers.append(user)
        
        # Создаём сотрудников (повара, уборщица, дворник, кассиры)
        # Для каждой точки создадим своих сотрудников
        employees = []
        for g in groups:
            # Кассиры уже есть в системе как пользователи, добавим им профили сотрудников
            for cash_user in [u for u in cashiers if u in g.members.all()]:
                emp = Employee.objects.create(
                    group=g,
                    user=cash_user,
                    name=cash_user.username.capitalize(),
                    position='cashier',
                    default_daily_rate=Decimal('1200')
                )
                employees.append(emp)
            # Повар
            cook = Employee.objects.create(
                group=g,
                user=None,
                name=f'Повар {g.name}',
                position='cashier',  # или официант, но у нас только две роли, оставим cashier
                default_daily_rate=Decimal('1500')
            )
            employees.append(cook)
            # Уборщица
            cleaner = Employee.objects.create(
                group=g,
                user=None,
                name=f'Уборщица {g.name}',
                position='cashier',
                default_daily_rate=Decimal('900')
            )
            employees.append(cleaner)
            # Дворник (только для 3х точек, чтобы было разнообразие)
            if g.id % 2 == 0:
                janitor = Employee.objects.create(
                    group=g,
                    user=None,
                    name=f'Дворник {g.name}',
                    position='cashier',
                    default_daily_rate=Decimal('1000')
                )
                employees.append(janitor)
        
        self.stdout.write(f"Создано групп: {len(groups)}, сотрудников: {len(employees)}")

        # ---- Базовая номенклатура сырья ----
        products_data = [
            {'name': 'Мука пшеничная', 'default_waste': 2.0},
            {'name': 'Яйца куриные', 'default_waste': 1.0},
            {'name': 'Молоко 3.2%', 'default_waste': 0.5},
            {'name': 'Огурцы свежие', 'default_waste': 5.0},
            {'name': 'Помидоры', 'default_waste': 4.0},
            {'name': 'Масло растительное', 'default_waste': 0.0},
            {'name': 'Сахар', 'default_waste': 0.0},
            {'name': 'Кофе в зернах', 'default_waste': 1.5},
            {'name': 'Говядина (фарш)', 'default_waste': 3.0},
            {'name': 'Картофель', 'default_waste': 8.0},
        ]
        products = {}
        for g in groups:
            for p in products_data:
                prod = BaseProduct.objects.create(
                    group=g,
                    name=p['name'],
                    default_waste_percent=Decimal(p['default_waste'])
                )
                products[(g.id, p['name'])] = prod
        
        self.stdout.write("Созданы базовые продукты для каждой точки")

        # ---- Поставки (закупки) с разными ценами и отходами ----
        purchase_date = date.today() - timedelta(days=15)
        # Для каждого продукта в каждой точке сделаем одну поставку (можно больше)
        for (g_id, p_name), prod in products.items():
            # Разные цены для имитации колебаний
            if 'Мука' in p_name:
                price_kg = Decimal('80')
                weight = Decimal('10000')  # 10 кг
            elif 'Яйца' in p_name:
                price_kg = Decimal('120')
                weight = Decimal('3000')
            elif 'Молоко' in p_name:
                price_kg = Decimal('70')
                weight = Decimal('15000')
            elif 'Огурцы' in p_name:
                price_kg = Decimal('250')
                weight = Decimal('5000')
            elif 'Помидоры' in p_name:
                price_kg = Decimal('200')
                weight = Decimal('5000')
            elif 'Масло' in p_name:
                price_kg = Decimal('150')
                weight = Decimal('5000')
            elif 'Сахар' in p_name:
                price_kg = Decimal('60')
                weight = Decimal('8000')
            elif 'Кофе' in p_name:
                price_kg = Decimal('1200')
                weight = Decimal('2000')
            elif 'Говядина' in p_name:
                price_kg = Decimal('500')
                weight = Decimal('8000')
            elif 'Картофель' in p_name:
                price_kg = Decimal('40')
                weight = Decimal('20000')
            else:
                price_kg = Decimal('100')
                weight = Decimal('5000')
            
            total_price = price_kg * weight / 1000  # цена за кг, переводим в рубли за граммы? Удобнее хранить в граммах.
            # total_price уже за указанный вес (в граммах? Нет, weight в граммах, price_kg за кг.
            # Пересчитаем: total_price = (weight/1000) * price_kg
            total_price = (weight / 1000) * price_kg
            
            entry = ProductEntry.objects.create(
                group=prod.group,
                base_product=prod,
                total_weight_g=weight,
                total_price=total_price,
                purchase_date=purchase_date,
                author=admin
            )
            # Если хотим задать фактический отход, можно переопределить waste_weight_g, но оставим расчёт по умолчанию
            entry.save()
        
        # ---- Блюда и техкарты ----
        dishes_info = [
            {
                'name': 'Пицца Маргарита',
                'price': 450,
                'ingredients': [
                    ('Мука пшеничная', 200, 200),   # (название продукта, вес брутто, вес нетто)
                    ('Помидоры', 80, 75),
                    ('Масло растительное', 10, 10),
                ]
            },
            {
                'name': 'Бургер классический',
                'price': 320,
                'ingredients': [
                    ('Говядина (фарш)', 150, 140),
                    ('Огурцы свежие', 30, 28),
                    ('Помидоры', 40, 38),
                ]
            },
            {
                'name': 'Картофель фри',
                'price': 150,
                'ingredients': [
                    ('Картофель', 200, 180),
                    ('Масло растительное', 15, 15),
                ]
            },
            {
                'name': 'Капучино',
                'price': 180,
                'ingredients': [
                    ('Кофе в зернах', 12, 12),
                    ('Молоко 3.2%', 150, 150),
                    ('Сахар', 10, 10),
                ]
            },
            {
                'name': 'Омлет с помидорами',
                'price': 210,
                'ingredients': [
                    ('Яйца куриные', 120, 115),
                    ('Помидоры', 50, 47),
                    ('Молоко 3.2%', 40, 40),
                ]
            },
            {
                'name': 'Салат овощной',
                'price': 190,
                'ingredients': [
                    ('Огурцы свежие', 60, 55),
                    ('Помидоры', 70, 65),
                    ('Масло растительное', 10, 10),
                ]
            },
            {
                'name': 'Кофе американо',
                'price': 120,
                'ingredients': [
                    ('Кофе в зернах', 10, 10),
                ]
            },
            {
                'name': 'Греческий салат',
                'price': 280,
                'ingredients': [
                    ('Огурцы свежие', 70, 65),
                    ('Помидоры', 80, 75),
                ]
            },
        ]
        
        all_dishes = {}
        for g in groups:
            for dish_data in dishes_info:
                dish = Dish.objects.create(
                    group=g,
                    name=dish_data['name'],
                    price=Decimal(dish_data['price']),
                    author=admin
                )
                for ing_name, raw_g, cooked_g in dish_data['ingredients']:
                    prod = products.get((g.id, ing_name))
                    if not prod:
                        self.stdout.write(f"Не найден продукт {ing_name} для точки {g.name}, пропускаем")
                        continue
                    DishIngredient.objects.create(
                        dish=dish,
                        base_product=prod,
                        weight_raw_g=Decimal(raw_g),
                        weight_cooked_g=Decimal(cooked_g)
                    )
                all_dishes[(g.id, dish_data['name'])] = dish
        
        self.stdout.write("Созданы блюда и техкарты")

        # ---- Продажи за последние 30 дней ----
        today = date.today()
        # Распределим продажи: точки 1 и 2 (убыточные) будут иметь мало продаж, остальные много
        for g in groups:
            # Количество проданных блюд в день (в среднем)
            if g.id in [1,2]:
                avg_orders = random.randint(5, 15)   # мало
            else:
                avg_orders = random.randint(30, 80)  # много
            
            # Выбираем случайные блюда из созданных
            group_dishes = list(Dish.objects.filter(group=g))
            if not group_dishes:
                continue
            for day_offset in range(25, -1, -1):  # последние 26 дней (чтобы не было пусто)
                sale_date = today - timedelta(days=day_offset)
                # Количество продаж в этот день (с колебаниями)
                num_sales = max(0, int(random.gauss(avg_orders, avg_orders * 0.3)))
                for _ in range(num_sales):
                    dish = random.choice(group_dishes)
                    quantity = random.randint(1, 5)
                    # Цена продажи может немного отличаться от базовой (акции)
                    price = dish.price * Decimal(random.uniform(0.95, 1.05))
                    Sale.objects.create(
                        group=g,
                        dish=dish,
                        quantity=quantity,
                        price_per_unit=price,
                        sale_date=sale_date
                    )
        self.stdout.write("Продажи добавлены")

        # ---- Расходы (операционные) ----
        # Для убыточных точек добавим больше расходов
        for g in groups:
            expense_dates = [today - timedelta(days=i) for i in range(0, 30, 5)]  # каждые 5 дней
            for exp_date in expense_dates:
                if g.id in [1,2]:
                    # убыточные: коммуналка, реклама, хозтовары — выше
                    expenses = [
                        ('Аренда', Decimal('50000')),
                        ('Электричество', Decimal('15000')),
                        ('Реклама', Decimal('20000')),
                        ('Хозтовары', Decimal('8000')),
                        ('Услуги банка', Decimal('3000')),
                    ]
                else:
                    expenses = [
                        ('Аренда', Decimal('40000')),
                        ('Электричество', Decimal('12000')),
                        ('Реклама', Decimal('5000')),
                        ('Хозтовары', Decimal('5000')),
                        ('Услуги банка', Decimal('2000')),
                    ]
                for title, amount in expenses:
                    OperatingExpense.objects.create(
                        group=g,
                        title=title,
                        amount=amount,
                        expense_date=exp_date
                    )
        self.stdout.write("Расходы добавлены")

        # ---- Списания (брак) ----
        for g in groups:
            # Берём все продукты точки
            prods = BaseProduct.objects.filter(group=g)
            for prod in prods:
                # Количество списаний: для убыточных точек больше
                if g.id in [1,2]:
                    spoilage_qty = random.randint(500, 2000)  # граммов в месяц
                else:
                    spoilage_qty = random.randint(100, 800)
                if spoilage_qty > 0:
                    spoilage_date = today - timedelta(days=random.randint(1, 28))
                    Spoilage.objects.create(
                        group=g,
                        base_product=prod,
                        quantity_g=Decimal(spoilage_qty),
                        reason='Испорчено / бой',
                        spoilage_date=spoilage_date
                    )
        self.stdout.write("Списания добавлены")

        # ---- Смены сотрудников ----
        # За последние 30 дней для каждого сотрудника создадим несколько смен
        for emp in employees:
            # Кассиры работали почти каждый день, повара/уборщики - через день
            if emp.position == 'cashier' and emp.user:  # кассир с пользователем
                work_days = 22
            else:
                work_days = 15
            shift_dates = [today - timedelta(days=i) for i in range(0, 30, 2)][:work_days]
            for sd in shift_dates:
                daily_rate = emp.default_daily_rate
                bonus = Decimal(random.randint(0, 500))
                fine = Decimal(random.randint(0, 200)) if random.random() < 0.1 else Decimal(0)
                EmployeeShift.objects.create(
                    group=emp.group,
                    employee=emp,
                    date=sd,
                    daily_rate=daily_rate,
                    bonus=bonus,
                    fine=fine
                )
        self.stdout.write("Смены сотрудников добавлены")

        self.stdout.write(self.style.SUCCESS("База данных успешно заполнена тестовыми данными!"))
        self.stdout.write("Администратор: логин admin, пароль admin")
        for i, g in enumerate(groups, 1):
            self.stdout.write(f"Точка {g.name}: кассир cashier{i} (пароль 123)")