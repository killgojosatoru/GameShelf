from nicegui import ui
from peewee import IntegrityError

from database import db, Game, Genre, Platform, User, Order, OrderItem
from auth import hash_password, verify_password
from cart import cart, add_to_cart, remove_from_cart, clear_cart, get_cart_count


db.connect(reuse_if_open=True)

current_user = {'user': None}


# Главная часть
ui.label('GameShelf').classes('text-3xl font-bold')
ui.label('Твой каталог видеоигр')

user_status = ui.label('Вы не авторизованы')

ui.separator()


# Панель администратора
admin_panel = ui.column().classes('w-full')


# Регистрация
with ui.dialog() as register_dialog, ui.card():
    ui.label('Регистрация').classes('text-xl font-bold')

    reg_username = ui.input('Логин')
    reg_password = ui.input('Пароль').props('type=password')
    reg_password_again = ui.input('Повторите пароль').props('type=password')

    def register():
        username = reg_username.value.strip()
        password = reg_password.value

        if not username or not password:
            ui.notify('Заполните все поля', type='warning')
            return

        if len(password) < 6:
            ui.notify('Пароль должен содержать минимум 6 символов')
            return

        if password != reg_password_again.value:
            ui.notify('Пароли не совпадают')
            return

        try:
            User.create(
                username=username,
                password_hash=hash_password(password),
                role='user'
            )
            ui.notify('Регистрация успешна!')
            register_dialog.close()

        except IntegrityError:
            ui.notify('Такой логин уже существует', type='warning')

    ui.button('Зарегистрироваться', on_click=register)
    ui.button('Закрыть', on_click=register_dialog.close)


# Вход
with ui.dialog() as login_dialog, ui.card():
    ui.label('Вход').classes('text-xl font-bold')

    login_username = ui.input('Логин')
    login_password = ui.input('Пароль').props('type=password')

    def login():
        user = User.get_or_none(
            User.username == login_username.value.strip()
        )

        if user and verify_password(
            login_password.value,
            user.password_hash
        ):
            current_user['user'] = user

            if user.role == 'admin':
                user_status.set_text(
                    f'Вы вошли как администратор: {user.username}'
                )
            else:
                user_status.set_text(
                    f'Вы вошли как: {user.username}'
                )

            render_admin_panel()

            ui.notify('Вы успешно вошли!')
            login_dialog.close()

        else:
            ui.notify('Неверный логин или пароль', type='negative')

    ui.button('Войти', on_click=login)
    ui.button('Закрыть', on_click=login_dialog.close)


with ui.row():
    ui.button('Войти', on_click=login_dialog.open)
    ui.button('Регистрация', on_click=register_dialog.open)


# Выход
def logout():
    current_user['user'] = None

    user_status.set_text('Вы не авторизованы')
    render_admin_panel()

    ui.notify('Вы вышли из аккаунта')


ui.button('Выйти', on_click=logout)


# Поиск и фильтры
ui.separator()
ui.label('Поиск и фильтры').classes('text-xl font-bold')

search = ui.input('Поиск игры').classes('w-full')

sort = ui.select(
    ['По названию', 'Сначала новые', 'Сначала старые'],
    value='По названию',
    label='Сортировка'
)

genre_filter = ui.select(
    ['Все жанры'] + [g.name for g in Genre.select()],
    value='Все жанры',
    label='Фильтр по жанру'
)

platform_filter = ui.select(
    ['Все платформы'] + [p.name for p in Platform.select()],
    value='Все платформы',
    label='Фильтр по платформе'
)

year_filter = ui.select(
    ['Все годы'] + [
        str(y[0])
        for y in Game.select(Game.release_year)
        .where(Game.release_year.is_null(False))
        .distinct()
        .order_by(Game.release_year.desc())
        .tuples()
    ],
    value='Все годы',
    label='Год выпуска'
)

favorite_only = ui.checkbox('Только избранное')


def update_genres():
    genre_filter.set_options(
        ['Все жанры'] + [g.name for g in Genre.select()]
    )


def update_platforms():
    platform_filter.set_options(
        ['Все платформы'] + [p.name for p in Platform.select()]
    )


def update_years():
    years = [
        str(y[0])
        for y in Game.select(Game.release_year)
        .where(Game.release_year.is_null(False))
        .distinct()
        .order_by(Game.release_year.desc())
        .tuples()
    ]

    year_filter.set_options(['Все годы'] + years)


# Корзина
cart_label = ui.label('Корзина: 0 игр')


def update_cart_label():
    cart_label.set_text(
        f'Корзина: {get_cart_count()} игр'
    )


def add_game_to_cart(game):
    add_to_cart(game)

    ui.notify(
        f'{game.title} добавлена в корзину',
        type='positive'
    )

    update_cart_label()


def remove_cart_item(game_id, dialog):
    remove_from_cart(game_id)

    dialog.close()
    update_cart_label()
    show_cart()


def show_cart():
    with ui.dialog() as dialog, ui.card().classes('w-96'):
        ui.label('Корзина').classes('text-2xl font-bold')

        if not cart:
            ui.label('Корзина пуста')

        else:
            for game_id, item in list(cart.items()):
                with ui.row().classes(
                    'w-full items-center justify-between'
                ):
                    ui.label(
                        f"{item['game'].title} × {item['quantity']}"
                    )

                    ui.button(
                        'Удалить',
                        on_click=lambda gid=game_id:
                            remove_cart_item(gid, dialog)
                    )

        ui.button(
            'Оформить заказ',
            on_click=lambda: checkout(dialog)
        )

        ui.button('Закрыть', on_click=dialog.close)

    dialog.open()


# Оформление заказа
def checkout(dialog):
    if not cart:
        ui.notify('Корзина пуста', type='warning')
        return

    if current_user['user'] is None:
        ui.notify('Сначала войдите в аккаунт', type='warning')
        return

    order = Order.create(
        user=current_user['user']
    )

    for item in cart.values():
        OrderItem.create(
            order=order,
            game=item['game'],
            quantity=item['quantity']
        )

    clear_cart()
    update_cart_label()

    dialog.close()

    ui.notify('Заказ успешно оформлен!', type='positive')


ui.button('Открыть корзину', on_click=show_cart)


# Управление заказами
def save_order_status(order, new_status, dialog):
    user = current_user['user']

    if user is None or user.role != 'admin':
        ui.notify('Недостаточно прав', type='negative')
        return

    order.status = new_status
    order.save()

    ui.notify('Статус заказа обновлён')

    dialog.close()
    show_orders()


def show_orders():
    user = current_user['user']

    if user is None:
        ui.notify('Сначала войдите в аккаунт', type='warning')
        return

    is_admin = user.role == 'admin'

    if is_admin:
        orders = Order.select().order_by(Order.created_at.desc())
    else:
        orders = (
            Order.select()
            .where(Order.user == user)
            .order_by(Order.created_at.desc())
        )

    with ui.dialog() as dialog, ui.card().classes('w-96'):
        ui.label('Заказы').classes('text-2xl font-bold')

        if not orders.exists():
            ui.label('Заказов пока нет')

        for order in orders:
            ui.separator()

            ui.label(f'Заказ №{order.id}').classes('font-bold')

            ui.label(
                f'Покупатель: {order.user.username}'
            )

            ui.label(
                f'Дата: {order.created_at.strftime("%d.%m.%Y %H:%M")}'
            )

            if is_admin:
                status_select = ui.select(
                    ['Новый', 'В обработке', 'Выполнен', 'Отменён'],
                    value=order.status,
                    label='Статус заказа'
                )

                ui.button(
                    'Сохранить статус',
                    on_click=lambda o=order, s=status_select:
                        save_order_status(o, s.value, dialog)
                )

            else:
                ui.label(f'Статус: {order.status}')

            for item in order.items:
                ui.label(
                    f'{item.game.title} × {item.quantity}'
                )

        ui.button('Закрыть', on_click=dialog.close)

    dialog.open()


ui.button('Мои заказы', on_click=show_orders)


# Каталог
ui.separator()
ui.label('Каталог игр').classes('text-xl font-bold')


def toggle_favorite(game):
    game.is_favorite = not game.is_favorite
    game.save()

    show_games.refresh()


# Карточка игры
def show_game_details(game):
    user = current_user['user']
    is_admin = user is not None and user.role == 'admin'

    with ui.dialog() as dialog, ui.card().classes('w-96'):
        ui.label(game.title).classes('text-2xl font-bold')

        ui.label(f'Описание: {game.description or "Нет описания"}')
        ui.label(f'Год выпуска: {game.release_year or "Не указан"}')
        ui.label(f'Жанр: {game.genre.name}')
        ui.label(f'Платформа: {game.platform.name}')

        def change_favorite():
            game.is_favorite = not game.is_favorite
            game.save()

            dialog.close()
            show_games.refresh()

        # Редактирование доступно только администратору
        if is_admin:

            def edit_game():
                with ui.dialog() as edit_dialog, ui.card().classes('w-96'):
                    ui.label('Редактирование игры').classes(
                        'text-xl font-bold'
                    )

                    title_input = ui.input(
                        'Название',
                        value=game.title
                    )

                    description_input = ui.textarea(
                        'Описание',
                        value=game.description or ''
                    )

                    year_input = ui.number(
                        'Год выпуска',
                        value=game.release_year or 2020
                    )

                    genres = list(Genre.select())
                    platforms = list(Platform.select())

                    genre_select = ui.select(
                        {g.id: g.name for g in genres},
                        value=game.genre.id,
                        label='Жанр'
                    )

                    platform_select = ui.select(
                        {p.id: p.name for p in platforms},
                        value=game.platform.id,
                        label='Платформа'
                    )

                    def save_changes():
                        if not title_input.value:
                            ui.notify(
                                'Введите название игры',
                                type='warning'
                            )
                            return

                        if not genre_select.value or not platform_select.value:
                            ui.notify(
                                'Выберите жанр и платформу',
                                type='warning'
                            )
                            return

                        game.title = title_input.value
                        game.description = description_input.value

                        game.release_year = (
                            int(year_input.value)
                            if year_input.value else None
                        )

                        game.genre = Genre.get_by_id(
                            genre_select.value
                        )

                        game.platform = Platform.get_by_id(
                            platform_select.value
                        )

                        game.save()

                        edit_dialog.close()
                        dialog.close()

                        show_games.refresh()

                        ui.notify('Игра обновлена')

                    ui.button('Сохранить', on_click=save_changes)
                    ui.button('Отмена', on_click=edit_dialog.close)

                edit_dialog.open()

            def delete_game():
                game.delete_instance()

                dialog.close()
                show_games.refresh()

                ui.notify('Игра удалена')

            ui.button(
                'Редактировать игру',
                on_click=edit_game
            )

            ui.button(
                'Удалить игру',
                on_click=delete_game,
                color='negative'
            )

        ui.button(
            'Убрать из избранного' if game.is_favorite else 'В избранное',
            on_click=change_favorite
        )

        ui.button('Закрыть', on_click=dialog.close)

    dialog.open()


# Отображение каталога
@ui.refreshable
def show_games():
    games = Game.select()

    if search.value:
        games = games.where(
            (Game.title.contains(search.value)) |
            (Game.description.contains(search.value))
        )

    if genre_filter.value != 'Все жанры':
        games = games.join(Genre).where(
            Genre.name == genre_filter.value
        )

    if platform_filter.value != 'Все платформы':
        games = games.join(Platform).where(
            Platform.name == platform_filter.value
        )

    if year_filter.value != 'Все годы':
        games = games.where(
            Game.release_year == int(year_filter.value)
        )

    if favorite_only.value:
        games = games.where(Game.is_favorite == True)

    if sort.value == 'По названию':
        games = games.order_by(Game.title)

    elif sort.value == 'Сначала новые':
        games = games.order_by(Game.release_year.desc())

    else:
        games = games.order_by(Game.release_year.asc())

    if not games.exists():
        ui.label('Игры не найдены')
        return

    for game in games:
        with ui.card().classes('w-full'):
            with ui.row().classes(
                'w-full items-center justify-between'
            ):
                ui.label(game.title).classes('text-lg font-bold')

                ui.button(
                    'В корзину',
                    on_click=lambda g=game: add_game_to_cart(g)
                )

                ui.button(
                    '⭐' if game.is_favorite else '☆',
                    on_click=lambda g=game: toggle_favorite(g)
                ).props('flat round')

            ui.label(game.description or 'Описание отсутствует')

            ui.button(
                'Подробнее',
                on_click=lambda g=game: show_game_details(g)
            )

            ui.label(f'Год: {game.release_year or "Не указан"}')
            ui.label(f'Жанр: {game.genre.name}')
            ui.label(f'Платформа: {game.platform.name}')


# Панель добавления игр
def render_admin_panel():
    admin_panel.clear()

    user = current_user['user']

    if user is None or user.role != 'admin':
        return

    with admin_panel:
        ui.separator()

        ui.label('Панель администратора').classes(
            'text-2xl font-bold'
        )

        ui.label('Добавить игру').classes(
            'text-xl font-bold'
        )

        title_input = ui.input('Название игры')
        description_input = ui.textarea('Описание')

        year_input = ui.number(
            'Год выпуска',
            min=1950,
            max=2030
        )

        genre_input = ui.input('Жанр')
        platform_input = ui.input('Платформа')

        def add_game():
            if (
                not title_input.value
                or not genre_input.value
                or not platform_input.value
            ):
                ui.notify(
                    'Заполните название, жанр и платформу',
                    type='warning'
                )
                return

            genre = Genre.get_or_create(
                name=genre_input.value
            )[0]

            platform = Platform.get_or_create(
                name=platform_input.value
            )[0]

            Game.create(
                title=title_input.value,
                description=description_input.value,
                release_year=(
                    int(year_input.value)
                    if year_input.value else None
                ),
                genre=genre,
                platform=platform
            )

            ui.notify('Игра добавлена!')

            title_input.value = ''
            description_input.value = ''
            year_input.value = None
            genre_input.value = ''
            platform_input.value = ''

            update_genres()
            update_platforms()
            update_years()

            show_games.refresh()

        ui.button('Добавить игру', on_click=add_game)


# Запуск интерфейса
show_games()

search.on('change', lambda: show_games.refresh())
sort.on('change', lambda: show_games.refresh())
genre_filter.on('change', lambda: show_games.refresh())
platform_filter.on('change', lambda: show_games.refresh())
year_filter.on('change', lambda: show_games.refresh())

favorite_only.on_value_change(
    lambda: show_games.refresh()
)

ui.run()