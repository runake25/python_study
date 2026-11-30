import functools
import time
from collections import OrderedDict


def memoize(maxsize: int):
    if maxsize < 1:
        raise ValueError(f"Invalid maxsize {maxsize}")

    def decorate(func):
        cache = OrderedDict()

        @functools.wraps(func)
        def wrapper(*args, **kwargs):

            key = (args, tuple(sorted(kwargs.items())))

            if key in cache:
                cache.move_to_end(key)
                return cache[key]

            result = func(*args, **kwargs)
            if len(cache) >= maxsize:
                cache.popitem(last=False)
            cache[key] = result

            return result

        return wrapper

    return decorate


@memoize(maxsize=6)
def slow_square(n: int) -> int:
    time.sleep(1)
    return n * n


if __name__ == "__main__":
    print(slow_square(n=5))
    print(slow_square(2))
    print(slow_square(3))
    print(slow_square(3))

"""The issue for first in, first out is that it evicts by insertion age and ignore the practical use. of functions. 
So a hotkey will get thrown out based on their schedule instead of the actual metrics that matters, like hit rate."""
