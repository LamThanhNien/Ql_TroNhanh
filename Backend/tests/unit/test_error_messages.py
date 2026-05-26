from app.domain.exceptions import ConflictError, NotFoundError
from app.utils.error_messages import exception_to_user_message, normalize_backend_message


class TestNormalizeBackendMessage:
    def test_translates_not_found_pattern(self):
        assert (
            normalize_backend_message("Contract with id '123' not found")
            == "Không tìm thấy hợp đồng (ID: 123)."
        )

    def test_translates_known_domain_message(self):
        assert (
            normalize_backend_message("Can only terminate active contracts")
            == "Chỉ có thể kết thúc hợp đồng đang hiệu lực."
        )

    def test_keeps_friendly_vietnamese_message(self):
        assert (
            normalize_backend_message("Không thể xóa phòng đang được thuê")
            == "Không thể xóa phòng đang được thuê"
        )


class TestExceptionToUserMessage:
    def test_maps_not_found_error(self):
        error = NotFoundError("Room", 12)
        assert exception_to_user_message(error) == "Không tìm thấy phòng (ID: 12)."

    def test_maps_conflict_error(self):
        error = ConflictError("Tên đăng nhập 'admin' đã tồn tại")
        assert exception_to_user_message(error) == "Tên đăng nhập 'admin' đã tồn tại"
