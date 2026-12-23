"""예의 있게 페이지를 받는 HTTP 도우미: robots.txt를 지키고 요청 사이에 쉽니다."""
from __future__ import annotations

import logging
import time
import urllib.robotparser
from urllib.parse import urlsplit

import requests

log = logging.getLogger(__name__)

USER_AGENT = "marathon-calendar-collector/0.1 (+https://github.com/hay000000/marathon)"


class PoliteSession:
    def __init__(self, delay: float = 1.0, timeout: float = 20.0, retries: int = 2):
        self.delay = delay
        self.timeout = timeout
        self.retries = retries
        self.s = requests.Session()
        self.s.headers["User-Agent"] = USER_AGENT
        self._robots: dict[str, urllib.robotparser.RobotFileParser | None] = {}
        self._last: dict[str, float] = {}

    def allowed(self, url: str) -> bool:
        host = "{0.scheme}://{0.netloc}".format(urlsplit(url))
        if host not in self._robots:
            rp = urllib.robotparser.RobotFileParser()
            try:
                r = self.s.get(host + "/robots.txt", timeout=self.timeout)
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
                self._robots[host] = rp
            except requests.RequestException:
                self._robots[host] = None  # robots.txt를 못 받으면 막지 않음
        rp = self._robots[host]
        return True if rp is None else rp.can_fetch(USER_AGENT, url)

    def _wait(self, url: str) -> None:
        host = urlsplit(url).netloc
        gap = time.monotonic() - self._last.get(host, 0)
        if gap < self.delay:
            time.sleep(self.delay - gap)
        self._last[host] = time.monotonic()

    def get(self, url: str, check_robots: bool = True) -> requests.Response:
        if check_robots and not self.allowed(url):
            raise PermissionError(f"robots.txt가 막은 주소: {url}")
        err: Exception | None = None
        for attempt in range(self.retries + 1):
            self._wait(url)
            try:
                r = self.s.get(url, timeout=self.timeout)
                if 500 <= r.status_code < 600:  # 999 같은 차단 응답은 다시 시도하지 않음
                    raise requests.HTTPError(f"{r.status_code} {url}")
                r.encoding = r.apparent_encoding if not r.encoding or r.encoding.lower() == "iso-8859-1" else r.encoding
                return r
            except requests.RequestException as e:
                err = e
                log.warning("받기 실패 (%s/%s) %s: %s", attempt + 1, self.retries + 1, url, e)
                time.sleep(2 * (attempt + 1))
        raise err  # type: ignore[misc]
