
import re
import time
import socket
import ipaddress
import logging

from dataclasses import dataclass, field

from urllib.parse import (
    urlsplit,
    urljoin,
    urldefrag
)


logger = logging.getLogger(__name__)


@dataclass
class BrowserPage:

    url: str

    title: str

    content: str

    links: list = field(default_factory=list)


class NexusBrowser:

    MAX_BYTES = 2_000_000

    MAX_REDIRECTS = 4

    MAX_PAGE_CHARS = 7000

    BLOCKED_PATH = re.compile(
        r"/("
        r"login|logout|signin|signup|register|"
        r"checkout|cart|account|admin|delete|"
        r"payment|wp-admin|api"
        r")(?:/|$)",
        re.IGNORECASE
    )

    PRIORITY_WORDS = (
        "about",
        "company",
        "products",
        "services",
        "technology",
        "research",
        "team",
        "contact",
        "mission",
        "news",
        "blog",
        "features",
        "community"
    )

    # ======================================
    # PUBLIC URL VALIDATION
    # ======================================

    @staticmethod
    def valid_url(url):

        try:

            parsed = urlsplit(url)

            if parsed.scheme not in ("http", "https"):
                return False

            if not parsed.hostname:
                return False

            if parsed.username or parsed.password:
                return False

            if parsed.port not in (None, 80, 443):
                return False

            host = parsed.hostname.lower().rstrip(".")

            if host == "localhost":
                return False

            if host.endswith((
                ".localhost",
                ".local",
                ".internal",
                ".lan"
            )):
                return False

            try:

                address = ipaddress.ip_address(host)

                return address.is_global

            except ValueError:

                return "." in host

        except ValueError:

            return False

    @classmethod
    def public_host(cls, url):

        if not cls.valid_url(url):
            return False

        try:

            parsed = urlsplit(url)

            port = parsed.port or (
                443 if parsed.scheme == "https" else 80
            )

            addresses = socket.getaddrinfo(
                parsed.hostname,
                port,
                type=socket.SOCK_STREAM
            )

            return bool(addresses) and all(
                ipaddress.ip_address(item[4][0]).is_global
                for item in addresses
            )

        except (OSError, ValueError):

            return False

    # ======================================
    # DOMAIN COMPARISON
    # ======================================

    @staticmethod
    def domain(url):

        hostname = (
            urlsplit(url).hostname or ""
        ).lower()

        return hostname.removeprefix("www.")

    # ======================================
    # DOWNLOAD WEBPAGE
    # ======================================

    def download(self, url):

        import requests

        current = url

        deadline = time.monotonic() + 20

        try:

            with requests.Session() as session:

                session.trust_env = False

                for _ in range(self.MAX_REDIRECTS + 1):

                    if time.monotonic() > deadline:
                        return None

                    if not self.public_host(current):
                        return None

                    with session.get(
                        current,
                        headers={
                            "User-Agent": "NexusExplorer/0.5.1",
                            "Accept": (
                                "text/html,"
                                "application/xhtml+xml,"
                                "text/plain"
                            )
                        },
                        timeout=(5, 8),
                        stream=True,
                        allow_redirects=False
                    ) as response:

                        if response.status_code in (
                            301, 302, 303, 307, 308
                        ):

                            location = response.headers.get(
                                "Location"
                            )

                            if not location:
                                return None

                            current = urljoin(
                                current,
                                location
                            )

                            continue

                        if response.status_code != 200:
                            return None

                        content_type = response.headers.get(
                            "Content-Type",
                            ""
                        ).lower()

                        if not any(
                            value in content_type
                            for value in (
                                "text/html",
                                "text/plain",
                                "application/xhtml+xml"
                            )
                        ):
                            return None

                        chunks = []

                        total = 0

                        for chunk in response.iter_content(
                            chunk_size=65536
                        ):

                            if time.monotonic() > deadline:
                                return None

                            total += len(chunk)

                            if total > self.MAX_BYTES:
                                return None

                            chunks.append(chunk)

                        return (
                            current,
                            b"".join(chunks),
                            content_type
                        )

        except Exception:

            logger.debug(
                "Website download failed: %s",
                current,
                exc_info=True
            )

        return None

    # ======================================
    # DISCOVER INTERNAL LINKS
    # ======================================

    def discover_links(self, soup, base_url):

        links = []

        seen = {urldefrag(base_url)[0]}

        for anchor in soup.find_all("a", href=True):

            href = anchor.get("href", "").strip()

            if not href:
                continue

            target = urljoin(base_url, href)

            target = urldefrag(target)[0]

            if not self.valid_url(target):
                continue

            if self.domain(target) != self.domain(base_url):
                continue

            parsed = urlsplit(target)

            if parsed.query:
                continue

            if self.BLOCKED_PATH.search(parsed.path):
                continue

            if re.search(
                r"\.(pdf|zip|exe|png|jpg|jpeg|"
                r"webp|svg|mp4|mp3|css|js)$",
                parsed.path,
                re.IGNORECASE
            ):
                continue

            if target in seen:
                continue

            seen.add(target)

            label = anchor.get_text(
                " ",
                strip=True
            )

            links.append({
                "url": target,
                "label": label[:150]
            })

        return links[:100]

    # ======================================
    # READ ONE WEBPAGE
    # ======================================

    def read_page(self, url):

        import trafilatura

        from bs4 import BeautifulSoup

        downloaded = self.download(url)

        if downloaded is None:
            return None

        final_url, raw, content_type = downloaded

        if "text/plain" in content_type:

            return BrowserPage(
                url=final_url,
                title=self.domain(final_url),
                content=raw.decode(
                    "utf-8",
                    errors="replace"
                )[:self.MAX_PAGE_CHARS]
            )

        soup = BeautifulSoup(
            raw,
            "html.parser"
        )

        title = (
            soup.title.get_text(" ", strip=True)
            if soup.title
            else self.domain(final_url)
        )

        links = self.discover_links(
            soup,
            final_url
        )

        # First attempt structured article extraction.

        try:

            content = trafilatura.extract(
                raw,
                url=final_url,
                include_comments=False,
                include_tables=True,
                favor_recall=True
            ) or ""

        except Exception:

            content = ""

        # Fallback for homepages, shops and landing pages.

        if len(content.strip()) < 150:

            for tag in soup.find_all([
                "script",
                "style",
                "noscript",
                "svg",
                "iframe"
            ]):

                tag.decompose()

            body = (
                soup.find("main")
                or soup.body
                or soup
            )

            content = body.get_text(
                "\n",
                strip=True
            )

        content = re.sub(
            r"\n{3,}",
            "\n\n",
            content
        ).strip()

        return BrowserPage(
            url=final_url,
            title=title[:250],
            content=content[:self.MAX_PAGE_CHARS],
            links=links
        )

    # ======================================
    # RANK INTERNAL PAGES
    # ======================================

    def rank_links(self, links, question=""):

        keywords = {
            word
            for word in re.findall(
                r"[a-z]{4,}",
                question.lower()
            )
            if word not in {
                "tell", "about", "website",
                "browse", "everything",
                "please", "research"
            }
        }

        def score(link):

            text = (
                link["url"]
                + " "
                + link["label"]
            ).lower()

            priority = sum(
                word in text
                for word in self.PRIORITY_WORDS
            )

            relevance = sum(
                word in text
                for word in keywords
            )

            return priority * 2 + relevance * 3

        return sorted(
            links,
            key=score,
            reverse=True
        )

    # ======================================
    # EXPLORE A WEBSITE
    # ======================================

    def browse_site(
        self,
        url,
        question="",
        max_pages=4
    ):

        max_pages = max(
            1,
            min(int(max_pages), 6)
        )

        homepage = self.read_page(url)

        if homepage is None:
            return []

        pages = [homepage]

        visited = {homepage.url}

        ranked = self.rank_links(
            homepage.links,
            question
        )

        # Bounded exploration: do not crawl endlessly.

        attempts = 0

        for link in ranked:

            if len(pages) >= max_pages:
                break

            if attempts >= max_pages + 2:
                break

            target = link["url"]

            if target in visited:
                continue

            visited.add(target)

            attempts += 1

            page = self.read_page(target)

            if page is None:
                continue

            if self.domain(page.url) != self.domain(
                homepage.url
            ):
                continue

            if not page.content:
                continue

            if any(
                existing.url == page.url
                for existing in pages
            ):
                continue

            pages.append(page)

        return pages
