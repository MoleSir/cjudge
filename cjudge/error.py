def add_context(context: str):
    def decorator(fn):
        def wrapper(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except Exception as e:
                raise RuntimeError(f'{context}: {e}') from e
        return wrapper
    return decorator