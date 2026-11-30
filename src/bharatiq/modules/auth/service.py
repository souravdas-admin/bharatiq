import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from bharatiq.core.security import create_access_token, hash_password, verify_password
from bharatiq.modules.auth.models import User
from bharatiq.modules.auth.schemas import TokenResponse, UserRead, UserRegister


class EmailAlreadyRegisteredError(Exception):
    """Raised when registering an email that already exists."""


class InvalidCredentialsError(Exception):
    """Raised when email or password is incorrect."""


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def register_user(self, payload: UserRegister) -> UserRead:
        normalized_email = payload.email.strip().lower()
        existing = await self.db.scalar(select(User).where(User.email == normalized_email))
        if existing is not None:
            raise EmailAlreadyRegisteredError("An account with this email already exists.")

        user = User(
            email=normalized_email,
            full_name=payload.full_name.strip(),
            hashed_password=hash_password(payload.password),
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return UserRead.model_validate(user)

    async def authenticate_user(self, email: str, password: str) -> TokenResponse:
        normalized_email = email.strip().lower()
        user = await self.db.scalar(select(User).where(User.email == normalized_email))
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError("Invalid email or password.")

        token = create_access_token(subject=str(user.id))
        return TokenResponse(access_token=token)

    async def get_user_by_id(self, user_id: str) -> User | None:
        try:
            parsed_id = uuid.UUID(user_id)
        except ValueError:
            return None
        return await self.db.scalar(select(User).where(User.id == parsed_id))
