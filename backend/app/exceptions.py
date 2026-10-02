"""
Domain exceptions for Audiobook Reels Studio.
Repository layer raises these exceptions, and API routers convert them to HTTP error responses.
"""

class EntityNotFoundError(Exception):
    """Thực thể không tồn tại trong cơ sở dữ liệu -> Router chuyển thành HTTP 404."""
    pass


class InvalidStateTransitionError(Exception):
    """Trạng thái hiện tại không hợp lệ để thực hiện thao tác -> Router chuyển thành HTTP 409."""
    pass
