from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from app.database import Base


class Reviews(Base):
    """Модель отзыва о товаре."""
    __tablename__ = 'reviews'
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey('users.id'),
                                         nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey('products.id'),
                                            nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    comment_date: Mapped[datetime] = mapped_column(DateTime,
                                                   default=datetime.now)
    grade: Mapped[int] = mapped_column()
    is_active: Mapped[bool] = mapped_column(default=True)
    product: Mapped['Product'] = relationship('Product',
                                              back_populates='reviews')
    reviewer: Mapped['User'] = relationship('User', back_populates='reviews')

    @validates('grade')
    def validate_grade(self, key: str, value):
        """Проверяет, что оценка находится в диапазоне от 1 до 5."""
        if value <= 0 or value > 5:
            raise ValueError('Оценка может быть лишь от 1 до 5')
        return value
