
import re
import json
import logging

from dataclasses import dataclass, asdict

from datetime import datetime, timezone

from urllib.parse import urlsplit, quote

from explorer.browser import NexusBrowser


logger = logging.getLogger(__name__)


@dataclass
class WebSource:

    title: str
    url: str
    snippet: str = ""
    content: str = ""
    published: str = ""
    publisher: str = ""

    @property
    def domain(self):

        return urlsplit(self.url).hostname or ""


class ExplorerEngine:

    SEARCH_PATTERN = re.compile(
        r"\b("
        r"search|look\s+up|browse|"
        r"research|investigate|verify online|"
        r"check online|find online|"
        r"visit|open this website|"
        r"latest|recent news|breaking news|"
        r"news|headlines|"
        r"recent developments|"
        r"current|right now|today|"
        r"release date|weather|"
        r"price today|stock price"
        r")\b",
        re.IGNORECASE
    )

    NEWS_PATTERN = re.compile(
        r"\b("
        r"news|breaking|headlines|"
        r"recent developments|"
        r"latest developments"
        r")\b",
        re.IGNORECASE
    )

    URL_PATTERN = re.compile(
        r"https?://[^\s<>\"']+"
        r"|"
        r"(?<![\w@/])"
        r"(?:[a-z0-9](?:[a-z0-9-]{0,62})\.)+"
        r"(?:com|org|net|in|edu|gov|io|ai|"
        r"co|uk|jp|dev|info|app|tech|ac)"
        r"(?:/[^\s<>\"']*)?"
        r"(?![\w.-])",
        re.IGNORECASE
    )

    PRIVATE_QUERY_PATTERN = re.compile(
        r"\b("
        r"password|passcode|"
        r"api[\s_-]?key|"
        r"private key|access token|"
        r"credit card number|"
        r"bank account number|otp"
        r")\b",
        re.IGNORECASE
    )

    def __init__(
        self,
        max_results=6,
        read_pages=True,
        region="in-en"
    ):

        self.max_results = max(
            1,
            min(int(max_results), 10)
        )

        self.read_pages = bool(read_pages)

        self.region = region

        self.browser = NexusBrowser()

    # ======================================
    # RECOGNISE WEBSITE ADDRESSES
    # ======================================

    def extract_urls(self, text):

        urls = []

        for match in self.URL_PATTERN.finditer(text):

            url = match.group(0).rstrip(
                ".,;:!?)]}"
            )

            if not url.startswith(
                ("https://", "http://")
            ):

                url = "https://" + url

            if not self.valid_url(url):
                continue

            if url not in urls:
                urls.append(url)

        return urls[:2]

    # ======================================
    # DETECT RESEARCH INTENT
    # ======================================

    def is_explicit_search(self, text):

        return bool(
            re.match(
                r"^\s*/(?:research|search|news|browse)\b",
                text,
                re.IGNORECASE
            )
        )

    def should_search(
        self,
        text,
        automatic=False
    ):

        if self.is_explicit_search(text):
            return True

        if not automatic:
            return False

        if re.search(
            r"\b("
            r"do not search|don't search|"
            r"without searching|"
            r"don't browse|do not browse|"
            r"without internet"
            r")\b",
            text,
            re.IGNORECASE
        ):
            return False

        if self.extract_urls(text):
            return True

        return bool(
            self.SEARCH_PATTERN.search(text)
        )

    def prepare_query(self, text):

        query = re.sub(
            r"^\s*/(?:research|search|news|browse)\s*",
            "",
            text,
            flags=re.IGNORECASE
        )

        query = re.sub(
            r"^\s*(?:hey\s+)?nexus[,\s]+",
            "",
            query,
            flags=re.IGNORECASE
        )

        query = re.sub(
            r"^\s*(?:please\s+)?"
            r"(?:search the web for|"
            r"search online for|"
            r"search the internet for|"
            r"look up|browse|visit|"
            r"research online)\s+",
            "",
            query,
            flags=re.IGNORECASE
        )

        return " ".join(
            query.split()
        )[:500].strip()

    def is_news(self, text):

        if text.strip().lower().startswith("/news"):
            return True

        return bool(
            self.NEWS_PATTERN.search(text)
        )

    def get_time_limit(self, text):

        text = text.lower()

        if re.search(
            r"\b(today|breaking|yesterday)\b",
            text
        ):
            return "d"

        if re.search(
            r"\b(this week|past week|last week)\b",
            text
        ):
            return "w"

        if re.search(
            r"\b(latest|recent|this month)\b",
            text
        ):
            return "m"

        return None

    # ======================================
    # NETWORK SAFETY
    # ======================================

    @staticmethod
    def valid_url(url):

        return NexusBrowser.valid_url(url)

    @classmethod
    def public_host(cls, url):

        return NexusBrowser.public_host(url)

    # ======================================
    # RESILIENT INTERNET SEARCH
    # ======================================

    def raw_search(
        self,
        query,
        news=False,
        time_limit=None
    ):

        from ddgs import DDGS

        attempts = []

        if news:

            attempts.append((
                "news",
                self.region,
                time_limit,
                "auto"
            ))

            attempts.append((
                "text",
                self.region,
                time_limit,
                "auto"
            ))

        else:

            attempts.append((
                "text",
                self.region,
                time_limit,
                "auto"
            ))

        # Retry with relaxed region and time filters.

        attempts.append((
            "text",
            "us-en",
            None,
            "auto"
        ))

        attempts.append((
            "text",
            "uk-en",
            None,
            "auto"
        ))

        seen = set()

        for attempt in attempts:

            if attempt in seen:
                continue

            seen.add(attempt)

            method, region, freshness, backend = attempt

            try:

                client = DDGS(timeout=8)

                options = {
                    "region": region,
                    "safesearch": "moderate",
                    "max_results": self.max_results,
                    "backend": backend
                }

                if freshness:
                    options["timelimit"] = freshness

                search_function = (
                    client.news
                    if method == "news"
                    else client.text
                )

                results = search_function(
                    query,
                    **options
                )

                if results:

                    logger.info(
                        "Explorer search successful: %s",
                        method
                    )

                    return results

            except Exception as error:

                logger.warning(
                    "Explorer search attempt failed (%s): %s",
                    method,
                    type(error).__name__
                )

        return []

    # ======================================
    # NORMALISE SEARCH RESULTS
    # ======================================

    def normalise_results(self, results):

        sources = []

        seen = set()

        for result in results or []:

            url = str(
                result.get("href")
                or result.get("url")
                or ""
            ).strip()

            if not self.valid_url(url):
                continue

            key = url.split("#", 1)[0]

            if key in seen:
                continue

            seen.add(key)

            title = str(
                result.get("title")
                or urlsplit(url).hostname
                or "Web source"
            )

            snippet = str(
                result.get("body")
                or result.get("snippet")
                or ""
            )

            sources.append(
                WebSource(
                    title=title[:250],
                    url=url,
                    snippet=snippet[:2000],
                    published=str(
                        result.get("date") or ""
                    )[:100],
                    publisher=str(
                        result.get("source") or ""
                    )[:150]
                )
            )

            if len(sources) >= self.max_results:
                break

        return sources

    # ======================================
    # READ INDIVIDUAL WEBPAGE
    # ======================================

    def fetch_page(self, url):

        page = self.browser.read_page(url)

        return (
            page.content
            if page is not None
            else ""
        )

    # ======================================
    # DIRECT WEBSITE BROWSING
    # ======================================

    def browse_website(self, url, question=""):

        pages = self.browser.browse_site(
            url,
            question=question,
            max_pages=min(self.max_results, 4)
        )

        sources = []

        for page in pages:

            if not page.content:
                continue

            sources.append(
                WebSource(
                    title=page.title,
                    url=page.url,
                    snippet="Directly retrieved webpage.",
                    content=page.content,
                    publisher=urlsplit(
                        page.url
                    ).hostname or ""
                )
            )

        return sources

    # ======================================
    # COMBINE WEBSITE AND SEARCH EVIDENCE
    # ======================================

    def merge_sources(self, *groups):

        sources = []

        seen = set()

        for group in groups:

            for source in group:

                key = source.url.split("#", 1)[0]

                if key in seen:
                    continue

                seen.add(key)

                sources.append(source)

                if len(sources) >= self.max_results:
                    return sources

        return sources

    # ======================================
    # COMPLETE RESEARCH OPERATION
    # ======================================

    def search(self, text):

        if self.PRIVATE_QUERY_PATTERN.search(text):

            logger.warning(
                "Research query blocked by basic privacy filter."
            )

            return []

        query = self.prepare_query(text)

        if not query:
            return []

        urls = self.extract_urls(text)

        direct_sources = []

        browse_only = text.strip().lower().startswith(
            "/browse"
        )

        # Prioritise actual websites explicitly named.

        if self.read_pages:

            for url in urls:

                direct_sources.extend(
                    self.browse_website(
                        url,
                        question=text
                    )
                )

        if browse_only:
            return direct_sources[:self.max_results]

        # Supplement direct website content with
        # independent search results.

        if urls:

            search_query = (
                urlsplit(urls[0]).hostname
                or query
            )

        else:

            search_query = query

        results = self.raw_search(
            search_query,
            news=self.is_news(text),
            time_limit=self.get_time_limit(text)
        )

        search_sources = self.normalise_results(
            results
        )

        sources = self.merge_sources(
            direct_sources,
            search_sources
        )

        if self.read_pages:

            fetched = 0

            for source in sources:

                if source.content:
                    continue

                if fetched >= 3:
                    break

                fetched += 1

                page = self.browser.read_page(
                    source.url
                )

                if page and page.content:

                    source.content = page.content

                    source.url = page.url

                    source.title = (
                        page.title or source.title
                    )

        return self.merge_sources(sources)

    # ======================================
    # BUILD MODEL EVIDENCE
    # ======================================

    def build_context(self, sources):

        records = []

        for index, source in enumerate(
            sources,
            start=1
        ):

            record = asdict(source)

            record["source_id"] = index

            record["evidence_type"] = (
                "webpage extract"
                if source.content
                else "search snippet only"
            )

            records.append(record)

        return json.dumps(
            {
                "retrieved_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "sources": records
            },
            ensure_ascii=False,
            indent=2
        )

    # ======================================
    # FORMAT CLICKABLE SOURCES
    # ======================================

    def format_sources(self, sources):

        if not sources:
            return ""

        lines = [
            "\n\n---\n\n",
            "### Web sources\n"
        ]

        for index, source in enumerate(
            sources,
            start=1
        ):

            title = re.sub(
                r"[\[\]\r\n<>\\`*_]",
                "",
                source.title
            )

            url = quote(
                source.url,
                safe=":/?&=%#@+;,!$'*-._~"
            )

            evidence = (
                "Page read"
                if source.content
                else "Search snippet"
            )

            lines.append(
                f"- [{index}] "
                f"[{title}]({url})"
                f" — {source.domain}"
                f" · {evidence}"
            )

        return "\n".join(lines)
