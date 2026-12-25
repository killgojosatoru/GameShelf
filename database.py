
from peewee import *

db = SqliteDatabase("gameshelf.db")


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


def create_database():
    db.connect(reuse_if_open=True)
    db.create_tables(
        [Genre, Platform, Game, User],
        safe=True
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
