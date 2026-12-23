
from abc import ABC, abstractmethod
from typing import Iterator


class AIProvider(ABC):

    @abstractmethod
    def generate(
        self,
        messages: list[dict]
    ) -> Iterator[str]:
        pass
