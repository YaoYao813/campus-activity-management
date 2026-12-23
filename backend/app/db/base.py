from sqlalchemy import BigInteger, Integer
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import DeclarativeBase

# MySQL 使用 BIGINT UNSIGNED；SQLite 使用 INTEGER 以支持自增主键
BigIntId = (
    BigInteger().with_variant(mysql.BIGINT(unsigned=True), "mysql").with_variant(Integer, "sqlite")
)


class Base(DeclarativeBase):
    pass
