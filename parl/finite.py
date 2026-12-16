"""Finite DKT26 exception-count arithmetic for the public Koala profile."""

from math import isqrt
from .proximity import FIELD, N, H


def evaluate(a):
    if not isqrt(N * H) < a < N:
        raise ValueError("outside the strict Johnson range")
    lo, hi = 2, 2 * N * N
    while hi - lo > 1:
        m = (lo + hi) // 2
        if (2 * m * a) ** 2 >= (2 * m + 1) ** 2 * N * H:
            hi = m
        else:
            lo = m
    j = 2 * hi + 1
    mu = isqrt((j * j * N - 1) // (4 * H))
    height = (j * j * N - 1) // (12 * H)
    den = a - H
    num = den * ((2 * mu - 1) * height + (N - H - 1) * mu) + (N - H) * (
        height + mu + 4 * H * mu * height
    )
    count = N * den // (a * a - N * H)
    return dict(
        agreement=a,
        m=hi,
        mu=mu,
        height=height,
        exception_num=num,
        denom=den,
        list_max=count,
        sufficient=(num + count * den) * 2**128 <= FIELD * den,
    )


def audit():
    # Test every grid point between the Johnson boundary and the previous point.
    start = isqrt(N * H) + 1
    for a in range(start, 186200):
        r = evaluate(a)
        if r["sufficient"]:
            return dict(
                first=r,
                previous=evaluate(a - 1),
                points=a - start + 1,
                score_centibits=(N**12800 // a**12800).bit_length() - 1,
            )
    raise ValueError("no certified numerical point")


if __name__ == "__main__":
    import json

    print(json.dumps(audit(), indent=2))
