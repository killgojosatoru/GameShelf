
from nicegui import ui
from database import db, Game, Genre, Platform

db.connect(reuse_if_open=True)

ui.label('GameShelf 🎮').classes('text-3xl font-bold')
ui.label('Твой каталог видеоигр')

ui.separator()

ui.label('Добавить игру').classes('text-xl font-bold')

title = ui.input('Название игры')
description = ui.textarea('Описание')
year = ui.number('Год выпуска', min=1950, max=2030)
genre_input = ui.input('Жанр')
platform_input = ui.input('Платформа')


def add_game():
    if not title.value or not genre_input.value or not platform_input.value:
        ui.notify('Заполните название, жанр и платформу', type='warning')
        return

    genre = Genre.get_or_create(name=genre_input.value)[0]
    platform = Platform.get_or_create(name=platform_input.value)[0]

    Game.create(
        title=title.value,
        description=description.value,
        release_year=int(year.value) if year.value else None,
        genre=genre,
        platform=platform
    )

    ui.notify('Игра добавлена!')
    title.value = ''
    description.value = ''
    year.value = None
    genre_input.value = ''
    platform_input.value = ''

    update_genres()
    show_games.refresh()


ui.button('Добавить игру', on_click=add_game)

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

favorite_only = ui.checkbox('Только избранное')


def update_genres():
    genre_filter.set_options(
        ['Все жанры'] + [g.name for g in Genre.select()]
    )


def toggle_favorite(game):
    game.is_favorite = not game.is_favorite
    game.save()
    show_games.refresh()


ui.separator()
ui.label('Каталог игр').classes('text-xl font-bold')


@ui.refreshable
def show_games():
    games = Game.select()

    if search.value:
        games = games.where(Game.title.contains(search.value))

    if genre_filter.value != 'Все жанры':
        games = games.join(Genre).where(
            Genre.name == genre_filter.value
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
            with ui.row().classes('w-full items-center justify-between'):
                ui.label(game.title).classes('text-lg font-bold')

                ui.button(
                    '⭐' if game.is_favorite else '☆',
                    on_click=lambda g=game: toggle_favorite(g)
                ).props('flat round')

            ui.label(game.description or 'Описание отсутствует')
            ui.label(f'Год: {game.release_year or "Не указан"}')
            ui.label(f'Жанр: {game.genre.name}')
            ui.label(f'Платформа: {game.platform.name}')


show_games()

search.on('change', lambda: show_games.refresh())
sort.on('change', lambda: show_games.refresh())
genre_filter.on('change', lambda: show_games.refresh())
favorite_only.on_value_change(lambda: show_games.refresh())

ui.run()
