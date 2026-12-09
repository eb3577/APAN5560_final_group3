"""Expected errors shared by pipeline components."""


class ResourceUnavailable(RuntimeError):
    """A configured dataset, index, or local model is unavailable."""


class InvalidGeneratedAnswer(ValueError):
    """The generated answer has missing or invalid source citations."""
