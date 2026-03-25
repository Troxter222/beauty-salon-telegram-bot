from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, String, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.pool import NullPool


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    tg_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255))
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(String(255))
    phone: Mapped[str] = mapped_column(String(32))
    service: Mapped[str] = mapped_column(String(255))
    preferred_time: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class Database:
    def __init__(self, database_url: str) -> None:
        engine_kwargs = {"echo": False}
        if database_url.startswith("sqlite"):
            engine_kwargs["poolclass"] = NullPool

        self.engine = create_async_engine(database_url, **engine_kwargs)
        self.session_factory = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
        )

    async def init(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def upsert_user(self, telegram_user) -> User:
        async with self.session_factory() as session:
            user = await session.scalar(select(User).where(User.tg_id == telegram_user.id))
            full_name = telegram_user.full_name or "Без имени"
            username = telegram_user.username

            if user is None:
                user = User(
                    tg_id=telegram_user.id,
                    full_name=full_name,
                    username=username,
                )
                session.add(user)
            else:
                user.full_name = full_name
                user.username = username

            await session.commit()
            return user

    async def update_user_phone(self, tg_id: int, phone: str) -> None:
        async with self.session_factory() as session:
            user = await session.scalar(select(User).where(User.tg_id == tg_id))
            if user is None:
                return

            user.phone = phone
            await session.commit()

    async def create_lead(
        self,
        tg_id: int,
        name: str,
        phone: str,
        service: str,
        preferred_time: str,
    ) -> Lead:
        async with self.session_factory() as session:
            user = await session.scalar(select(User).where(User.tg_id == tg_id))
            if user is None:
                user = User(
                    tg_id=tg_id,
                    full_name=name,
                    username=None,
                    phone=phone,
                )
                session.add(user)
                await session.flush()
            else:
                user.full_name = name
                user.phone = phone

            lead = Lead(
                user_id=user.id,
                name=name,
                phone=phone,
                service=service,
                preferred_time=preferred_time,
            )
            session.add(lead)
            await session.commit()
            await session.refresh(lead)
            return lead

    async def get_user_ids(self) -> list[int]:
        async with self.session_factory() as session:
            rows = await session.scalars(select(User.tg_id))
            return list(rows.all())

    async def get_stats(self) -> dict[str, int]:
        async with self.session_factory() as session:
            users_total = await session.scalar(select(func.count()).select_from(User))
            leads_total = await session.scalar(select(func.count()).select_from(Lead))
            return {
                "users_total": int(users_total or 0),
                "leads_total": int(leads_total or 0),
            }
