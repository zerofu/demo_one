import time
import pytest
from onedatautilT.commons.common_fun import time_limited


def test_time_limited_success():
    @time_limited(exectime=2)
    def fast():
        time.sleep(0.1)
        return "ok"

    assert fast() == "ok"


def test_time_limited_timeout_raises():
    @time_limited(exectime=0.1)
    def slow():
        time.sleep(1)
        return "done"

    with pytest.raises(TimeoutError):
        slow()


def test_time_limited_timeout_return():
    @time_limited(exectime=0.1, timeout_return='TO')
    def slow2():
        time.sleep(1)
        return "done"

    assert slow2() == 'TO'

