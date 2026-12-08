import math
import random

from logstats import endpoint_stats


def line(method, target, status, rt):
    return f'10.0.0.1 - - [10/Oct/2025:13:55:36 +0200] "{method} {target} HTTP/1.1" {status} 120 {rt}'


def test_basic_normalisation_and_counts():
    lines = [
        line("GET", "/api/users/42?x=1", 200, 0.1),
        line("GET", "/api/users/7", 200, 0.3),
        line("GET", "/api/users/7/", 500, 0.2),
        line("POST", "/api/users", 201, 0.05),
        line("GET", "/", 200, 0.01),
        "ligne cassée",
        "",
    ]
    s = endpoint_stats(lines)
    assert set(s) == {"GET /api/users/:id", "POST /api/users", "GET /"}
    u = s["GET /api/users/:id"]
    assert u["count"] == 3
    assert u["p50"] == 0.2
    assert u["p95"] == 0.3
    assert u["error_rate"] == round(1 / 3, 4)
    assert s["GET /"]["count"] == 1


def test_mixed_segments_not_normalised():
    s = endpoint_stats([line("GET", "/api/v2/items/12/photos/3a", 200, 0.1)])
    assert list(s) == ["GET /api/v2/items/:id/photos/3a"]


def test_nearest_rank_percentiles():
    rts = [round(0.001 * i, 3) for i in range(1, 101)]
    random.Random(0).shuffle(rts)
    s = endpoint_stats([line("GET", "/x", 200, rt) for rt in rts])["GET /x"]
    srt = sorted(rts)
    assert s["p50"] == srt[math.ceil(0.50 * 100) - 1]
    assert s["p95"] == srt[math.ceil(0.95 * 100) - 1]
    assert s["count"] == 100
    assert s["error_rate"] == 0.0


def test_small_sample_p95():
    s = endpoint_stats([line("GET", "/y", 503, 1.5), line("GET", "/y", 200, 0.5)])["GET /y"]
    assert s["p50"] == 0.5
    assert s["p95"] == 1.5
    assert s["error_rate"] == 0.5


def test_empty():
    assert endpoint_stats([]) == {}
