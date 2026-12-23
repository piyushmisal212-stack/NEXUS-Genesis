
from explorer.engine import (
    ExplorerEngine,
    WebSource
)

from explorer.provider import (
    ExplorerProvider,
    RESEARCH_INSTRUCTIONS
)


# ==========================================
# MOCK INTELLIGENCE PROVIDER
# ==========================================

class MockProvider:

    def __init__(self):

        self.messages = []

        self.calls = 0

    def generate(self, messages):

        self.messages = messages

        self.calls += 1

        yield "Research response [1]."


# ==========================================
# MOCK EXPLORER ENGINE
# ==========================================

class MockExplorer(ExplorerEngine):

    def __init__(self):

        super().__init__(
            read_pages=False
        )

        self.search_calls = 0

        self.last_query = ""

    def search(self, text):

        self.search_calls += 1

        self.last_query = text

        return [
            WebSource(
                title="Robotics Research",
                url="https://example.com/robotics",
                snippet="Example robotic arm.",
                content="Robotics evidence."
            )
        ]


class FailingExplorer(MockExplorer):

    def search(self, text):

        raise RuntimeError(
            "Simulated search failure"
        )


def messages_for(text):

    return [
        {
            "role": "system",
            "content": "You are NEXUS."
        },
        {
            "role": "user",
            "content": text
        }
    ]


# ==========================================
# 1. ENGINE INITIALISATION
# ==========================================

def test_explorer_initialisation():

    engine = ExplorerEngine()

    assert engine.max_results == 6

    assert engine.read_pages is True


# ==========================================
# 2. EXPLICIT RESEARCH COMMAND
# ==========================================

def test_explicit_search():

    engine = ExplorerEngine()

    assert engine.should_search(
        "/research robotics"
    )


# ==========================================
# 3. AUTOMATIC SEARCH
# ==========================================

def test_automatic_search():

    engine = ExplorerEngine()

    assert engine.should_search(
        "What is the latest AI news?",
        automatic=True
    )


# ==========================================
# 4. AUTOMATIC SEARCH DISABLED
# ==========================================

def test_automatic_search_disabled():

    engine = ExplorerEngine()

    assert not engine.should_search(
        "What is the latest AI news?",
        automatic=False
    )


# ==========================================
# 5. NORMAL CONVERSATION
# ==========================================

def test_normal_conversation():

    engine = ExplorerEngine()

    assert not engine.should_search(
        "Explain Newton's laws.",
        automatic=True
    )


# ==========================================
# 6. QUERY PREPARATION
# ==========================================

def test_prepare_query():

    engine = ExplorerEngine()

    assert engine.prepare_query(
        "/research humanoid robotics"
    ) == "humanoid robotics"


# ==========================================
# 7. NEWS MODE
# ==========================================

def test_news_mode():

    engine = ExplorerEngine()

    assert engine.is_news(
        "/news India"
    )


# ==========================================
# 8. RECENCY FILTER
# ==========================================

def test_recency_filter():

    engine = ExplorerEngine()

    assert engine.get_time_limit(
        "Breaking news today"
    ) == "d"


# ==========================================
# 9. PUBLIC URL VALIDATION
# ==========================================

def test_public_url():

    assert ExplorerEngine.valid_url(
        "https://example.com/article"
    )


# ==========================================
# 10. REJECT LOCAL FILES
# ==========================================

def test_reject_local_file():

    assert not ExplorerEngine.valid_url(
        "file:///C:/Users/private.txt"
    )


# ==========================================
# 11. REJECT LOCALHOST
# ==========================================

def test_reject_localhost():

    assert not ExplorerEngine.valid_url(
        "http://localhost"
    )


# ==========================================
# 12. REJECT PRIVATE NETWORK
# ==========================================

def test_reject_private_ip():

    assert not ExplorerEngine.valid_url(
        "http://192.168.1.1"
    )


# ==========================================
# 13. DEDUPLICATE SEARCH RESULTS
# ==========================================

def test_duplicate_results():

    engine = ExplorerEngine()

    results = [
        {
            "title": "First",
            "href": "https://example.com/a"
        },
        {
            "title": "Duplicate",
            "href": "https://example.com/a"
        }
    ]

    sources = engine.normalise_results(
        results
    )

    assert len(sources) == 1


# ==========================================
# 14. SOURCE EVIDENCE
# ==========================================

def test_evidence_context():

    engine = ExplorerEngine()

    source = WebSource(
        title="Example",
        url="https://example.com",
        snippet="Useful evidence"
    )

    context = engine.build_context(
        [source]
    )

    assert "Useful evidence" in context

    assert "search snippet only" in context


# ==========================================
# 15. SOURCE LINKS
# ==========================================

def test_source_links():

    engine = ExplorerEngine()

    source = WebSource(
        title="Example",
        url="https://example.com"
    )

    result = engine.format_sources(
        [source]
    )

    assert "Web sources" in result

    assert "https://example.com" in result


# ==========================================
# 16. PROVIDER WITHOUT RESEARCH
# ==========================================

def test_provider_normal_response():

    original = MockProvider()

    explorer = MockExplorer()

    provider = ExplorerProvider(
        original,
        explorer
    )

    provider.configure(
        enabled=True,
        automatic=True
    )

    answer = "".join(
        provider.generate(
            messages_for("Hello Nexus")
        )
    )

    assert answer == (
        "Research response [1]."
    )

    assert explorer.search_calls == 0

    assert original.calls == 1


# ==========================================
# 17. LIVE RESEARCH INTEGRATION
# ==========================================

def test_provider_research():

    original = MockProvider()

    explorer = MockExplorer()

    provider = ExplorerProvider(
        original,
        explorer
    )

    provider.configure(
        enabled=True
    )

    answer = "".join(
        provider.generate(
            messages_for(
                "/research robotics"
            )
        )
    )

    assert explorer.search_calls == 1

    assert original.calls == 1

    assert "Web sources" in answer

    assert "https://example.com/robotics" in answer

    assert RESEARCH_INSTRUCTIONS in (
        original.messages[0]["content"]
    )

    assert "Robotics evidence." in (
        original.messages[-1]["content"]
    )


# ==========================================
# 18. DISABLED INTERNET ACCESS
# ==========================================

def test_internet_disabled():

    original = MockProvider()

    explorer = MockExplorer()

    provider = ExplorerProvider(
        original,
        explorer
    )

    list(
        provider.generate(
            messages_for(
                "/research robotics"
            )
        )
    )

    assert explorer.search_calls == 0

    assert "internet" in (
        original.messages[0]["content"]
    )


# ==========================================
# 19. RESEARCH FAILURE FALLBACK
# ==========================================

def test_search_failure():

    original = MockProvider()

    provider = ExplorerProvider(
        original,
        FailingExplorer()
    )

    provider.configure(
        enabled=True
    )

    answer = "".join(
        provider.generate(
            messages_for(
                "/research robotics"
            )
        )
    )

    assert "Web sources" not in answer

    assert "did not return usable evidence" in (
        original.messages[0]["content"]
    )


# ==========================================
# 20. PRESERVE ORIGINAL CONVERSATION
# ==========================================

def test_original_messages_unchanged():

    original = MockProvider()

    provider = ExplorerProvider(
        original,
        MockExplorer()
    )

    provider.configure(
        enabled=True
    )

    messages = messages_for(
        "/research robotics"
    )

    list(
        provider.generate(messages)
    )

    assert messages[0]["content"] == (
        "You are NEXUS."
    )

    assert messages[1]["content"] == (
        "/research robotics"
    )
