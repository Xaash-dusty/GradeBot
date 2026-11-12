class DBError(Exception):
    """Базовый класс для ошибок в базе данных"""


class CreateAccountError(DBError):
    """Ошибка создания аккаунта"""


class AlreadyBanError(DBError):
    """Пользователь уже забанен"""


class UserNotBannedError(DBError):
    """Пользователь не забанен"""


class IdsError(Exception):
    """Базовый класс для ошибок с id"""


class UnknownTelegramIdError(IdsError):
    """Неизвестный телеграм id"""


class UnknownRoleIdError(IdsError):
    """Неизвестный id роли"""


class UserDataNotFound(DBError):
    """Не найдены данные пользователя"""
