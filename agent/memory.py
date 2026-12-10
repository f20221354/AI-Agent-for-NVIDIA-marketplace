"""A. Conversation memory: what the customer has told us so far in this session.

Not a vector store. A follow-up such as "which of those are fanless?" or "is it still
available?" is answered against the requirements, the shortlist and the product from the
previous turns.
"""
from dataclasses import dataclass, field


@dataclass
class Session:
    constraints: dict = field(default_factory=dict)   # key -> (label, columns, test)
    categories: set | None = None                     # e.g. {"Partner System"}
    use_case: str | None = None                       # e.g. "drone"
    rank: str | None = None                           # column to rank the shortlist by
    note: str = ""                                    # what the use case assumes
    shortlist: list = field(default_factory=list)     # display names that passed last filter
    products: list = field(default_factory=list)      # products last talked about
    history: list = field(default_factory=list)       # (question, status)

    def reset(self):
        self.__init__()

    def remember(self, question, answer):
        self.history.append((question, answer.status))
        if answer.shortlist is not None:
            self.shortlist = answer.shortlist
        if answer.products:
            self.products = answer.products

    def summary(self):
        req = ", ".join(label for label, _, _ in self.constraints.values()) or "none"
        return f"use case: {self.use_case or '-'} | requirements: {req} | shortlist: {', '.join(self.shortlist) or '-'}"
