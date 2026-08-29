from scraper.retry import retry_backoff_delay


def test_retry_backoff_delay_is_exponential() -> None:
    assert retry_backoff_delay(retry_times=0, base_seconds=0.5) == 0.0
    assert retry_backoff_delay(retry_times=1, base_seconds=0.5) == 0.5
    assert retry_backoff_delay(retry_times=2, base_seconds=0.5) == 1.0
    assert retry_backoff_delay(retry_times=3, base_seconds=0.5) == 2.0
