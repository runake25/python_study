import pytest
from memo import memoize


def make_counted(maxsize):
    """A memoized identity function that records every time its body runs."""
    runs = []

    @memoize(maxsize=maxsize)
    def f(n, scale=1):
        """Return n times scale"""
        runs.append(n)
        return n * scale

    return f, runs


# Part 1: memoize


def test_second_call_with_same_argument_skips_the_body():
    f, runs = make_counted(maxsize=10)
    assert f(4) == 4
    assert f(4) == 4
    assert runs == [4]


def test_keeps_name_and_doc():
    f, _ = make_counted(maxsize=10)
    assert f.__name__ == "f"
    assert f.__doc__ == "Return n times scale"


def test_kwargs_order_does_not_matter():
    f, runs = make_counted(maxsize=10)
    assert f(n=3, scale=2) == 6
    assert f(scale=2, n=3) == 6
    assert runs == [3]


def test_positional_and_keyword_spellings_are_separate_keys():
    # Known trade-off, same as functools.lru_cache: correct answer, extra miss.
    f, runs = make_counted(maxsize=10)
    assert f(4) == f(n=4) == 4
    assert runs == [4, 4]


# Part 2: bounded cache (now LRU: a hit moves the key to newest)


@pytest.mark.parametrize("bad", [0, -1])
def test_bad_maxsize_raises_at_decoration(bad):
    with pytest.raises(ValueError):
        memoize(maxsize=bad)


def test_never_holds_more_than_maxsize():
    f, runs = make_counted(maxsize=2)
    for n in [1, 2, 3]:
        f(n)
    runs.clear()
    f(2)
    f(3)
    assert runs == []  # 2 and 3 are still cached
    f(1)
    assert runs == [1]  # 1 was evicted


def test_evicts_least_recently_used_not_oldest_inserted():
    f, runs = make_counted(maxsize=2)
    for n in [1, 2, 1, 1, 3, 1, 2]:
        f(n)
    # f(3) evicts 2 (1 was just used); FIFO would have evicted 1: [1, 2, 3, 1, 2]
    assert runs == [1, 2, 3, 2]


def test_each_function_gets_its_own_cache_when_decorator_is_reused():
    small = memoize(maxsize=3)

    @small
    def square(n):
        return n * n

    @small
    def cube(n):
        return n**3

    assert square(4) == 16
    assert cube(4) == 64


def test_exception_does_not_evict_or_cache():
    runs = []

    @memoize(maxsize=1)
    def g(n):
        runs.append(n)
        if n < 0:
            raise RuntimeError("bad input")
        return n

    g(1)
    with pytest.raises(RuntimeError):
        g(-1)
    g(1)
    assert runs == [1, -1]  # 1 survived the failed call
    with pytest.raises(RuntimeError):
        g(-1)
    assert runs == [1, -1, -1]  # the failure was not cached


# Part 3: a hot key survives a stream of one-off keys


def test_hot_key_is_never_evicted():
    f, runs = make_counted(maxsize=3)
    for n in [0, 1, 0, 2, 0, 3, 0, 4, 0]:
        f(n)
    # FIFO would recompute 0 after f(3) evicts it: [0, 1, 2, 3, 0, 4]
    assert runs == [0, 1, 2, 3, 4]


# Follow-up: recursion goes through the wrapper


def test_recursive_calls_hit_the_cache():
    runs = 0

    @memoize(maxsize=100)
    def fib(n):
        nonlocal runs
        runs += 1
        return n if n < 2 else fib(n - 1) + fib(n - 2)

    assert fib(30) == 832040
    assert runs == 31  # once per n in 0..30, not ~2.7 million
