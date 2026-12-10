
from decorator import handle_errors


@handle_errors
def divide_numbers(a, b):
    return a / b
