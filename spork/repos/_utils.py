from uuid import UUID


class NotSet:
    def __bool__(self):
        return False


NOT_SET = NotSet()


def parse_uuid(value: str) -> UUID | None:
    """`value` as a UUID, or None when it isn't one."""
    try:
        return UUID(value.strip())
    except ValueError:
        return None
