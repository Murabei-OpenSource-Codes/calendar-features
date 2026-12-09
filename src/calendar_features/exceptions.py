"""Domain exceptions for calendar feature pipelines."""


class CalendarFeaturesError(Exception):
    """Base exception for ``calendar_features`` failures.

    Exceptions expose ``message`` and ``payload`` for operators and
    downstream serializers.
    """

    def __init__(self, message: str, payload: dict | None = None):
        """Attach message and optional structured context.

        Args:
            message (str):
                Human-readable error description.
            payload (dict | None):
                Structured context; defaults to an empty dict.
        """
        super().__init__(message)
        self.message = message
        self.payload = {} if payload is None else payload

    def __str__(self) -> str:
        """Return message and payload for display.

        Returns:
            str:
                Message and serialized payload.
        """
        template = "{message}\nerror_payload={payload}"
        return template.format(message=self.message, payload=self.payload)

    def __repr__(self) -> str:
        """Return a debug representation.

        Returns:
            str:
                Class name, message, and payload.
        """
        template = (
            "{cls}(message={message!r}, payload={payload!r})")
        return template.format(
            cls=self.__class__.__name__,
            message=self.message,
            payload=self.payload)

    def to_dict(self) -> dict:
        """Serialize the exception for logs or APIs.

        Returns:
            dict:
                Keys ``type``, ``message``, and ``payload``.
        """
        return {
            "type": self.__class__.__name__,
            "message": self.message,
            "payload": self.payload,
        }


class CalendarFeaturesValidationError(CalendarFeaturesError):
    """Invalid configuration or DataFrame boundary checks."""

    def __init__(self, message: str, payload: dict | None = None):
        """Attach a message and optional structured context.

        Args:
            message (str):
                Template or final text; ``{placeholder}`` segments are
                filled from matching ``payload`` keys when possible.
            payload (dict | None):
                Structured context stored on ``self.payload``; also used
                to format ``message``.
        """
        context = {} if payload is None else dict(payload)
        try:
            message = message.format(**context)
        except (KeyError, ValueError, IndexError):
            pass
        super().__init__(message, context)
