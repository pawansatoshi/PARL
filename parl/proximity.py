"""Integer audit of a published sufficient condition. No proof service or live scoring."""

from fractions import Fraction as F
from math import isqrt

N = 262144
H = 131071
FIELD = 2130706433**6
SCALE = 10**16


def evaluate(a):
    """Use integer agreement a. Round the denominator down to bound MCA from above."""
    if not isqrt(N * H) < a < N:
        raise ValueError("outside strict Johnson range")
    rho = F(H, N)
    root_lower = F(isqrt(H * SCALE**2 // N), SCALE)
    delta = F(N - a, N)
    # m >= sqrt(rho)/(a/n - sqrt(rho)) iff (m*a)^2 >= (m+1)^2*n*h.
    lo, hi = 2, 2 * N * N
    while hi - lo > 1:
        m = (hi + lo) // 2
        if (m * a) ** 2 >= (m + 1) ** 2 * N * H:
            hi = m
        else:
            lo = m
    x = F(2 * hi + 1, 2)
    numerator = (
        N * (2 * x**5 + 3 * x * delta * rho) / (3 * rho * root_lower) + x / root_lower
    )
    size = N * (a - H) // (a * a - N * H)
    bound = (numerator + size) / FIELD
    return dict(
        agreement=a,
        m=hi,
        list_upper=size,
        gamma_num=bound.numerator,
        gamma_den=bound.denominator,
        sufficient=bound * 2**128 <= 1,
    )


def audit():
    lo, hi = isqrt(N * H), N - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if evaluate(mid)["sufficient"]:
            hi = mid
        else:
            lo = mid
    result = evaluate(hi)
    before = evaluate(lo)
    if not result["sufficient"] or before["sufficient"]:
        raise ValueError("unbracketed")
    result["score_centibits"] = (N**12800 // hi**12800).bit_length() - 1
    return {"sufficient_grid_point": result, "adjacent_inconclusive": before}
