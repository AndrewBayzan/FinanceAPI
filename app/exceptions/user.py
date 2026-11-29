class UsernameAlreadyExistsError(Exception):
    pass

class EmailAlreadyExistsError(Exception):
    pass

class InvalidEmailOrPassword(Exception):
    pass

class UserNotFound(Exception):
    pass

class AccountNotFound(Exception):
    pass