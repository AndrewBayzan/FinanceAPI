class TransactionNotFound(Exception):
    pass

class AccountNotFound(Exception):
    pass

class CategoryNotFound(Exception):
    pass

class TransferTransactionCategoryImmutable(Exception):
    pass

class TransferTransactionCannotBeUpdated(Exception):
    pass

class TransferTransactionCannotBeDeleted(Exception):
    pass