from peewee import *
from pathlib import Path
import sys
import shutil

if getattr(sys, 'frozen', False):
    app_dir = Path(sys.executable).resolve().parent
    bundled_db = Path(sys._MEIPASS) / 'gameshelf.db'
    db_path = app_dir / 'gameshelf.db'

    if not db_path.exists() and bundled_db.exists():
        shutil.copy2(bundled_db, db_path)
else:
    db_path = Path(__file__).resolve().parent / 'gameshelf.db'

db = SqliteDatabase(str(db_path))

class BaseModel(Model):
    class Meta:
        database = db


class Genre(BaseModel):
    name = CharField(unique=True)


class Platform(BaseModel):
    name = CharField(unique=True)


class Game(BaseModel):
    title = CharField()
    description = TextField(null=True)
    release_year = IntegerField(null=True)
    genre = ForeignKeyField(Genre, backref="games")
    platform = ForeignKeyField(Platform, backref="games")
    is_favorite = BooleanField(default=False)


class User(BaseModel):
    username = CharField(unique=True)
    password_hash = CharField()
    role = CharField(default='user')

class Order(BaseModel):
    user = ForeignKeyField(User, backref="orders")
    created_at = DateTimeField(default=__import__('datetime').datetime.now)
    status = CharField(default="Новый")


class OrderItem(BaseModel):
    order = ForeignKeyField(Order, backref="items")
    game = ForeignKeyField(Game, backref="order_items")
    quantity = IntegerField(default=1)


def create_database():
    db.connect(reuse_if_open=True)
    db.create_tables(
        [Genre, Platform, Game, User, Order, OrderItem],
        safe=True
    )

    user_columns = [
        row[1]
        for row in db.execute_sql("PRAGMA table_info(user)").fetchall()
    ]

    if "role" not in user_columns:
        db.execute_sql(
            "ALTER TABLE user ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'user'"
        )

    db.execute_sql(
        "UPDATE user SET role = 'admin' WHERE username = 'uwenixx'"
    )
    
    columns = [
        row[1]
        for row in db.execute_sql("PRAGMA table_info(game)").fetchall()
    ]

    if "is_favorite" not in columns:
        db.execute_sql(
            "ALTER TABLE game ADD COLUMN is_favorite BOOLEAN NOT NULL DEFAULT 0"
        )

    print("База данных GameShelf готова!")
    db.close()


if __name__ == "__main__":
    create_database()
