import random

# Danh sách vai diễn bạn đã cung cấp
ROLE_DISTRIBUTIONS = {
    5: [
        "Sói",
        "Tanner",
        "Tiên tri",
        "Kẻ cướp",
        "Kẻ gây rối",
        "Kẻ mất ngủ",
        "Say rượu",
        "Dân làng",
    ],
    6: [
        "Sói",
        "Sói con",
        "Tanner",
        "Tiên tri",
        "Kẻ cướp",
        "Kẻ gây rối",
        "Kẻ mất ngủ",
        "Say rượu",
        "Dân làng",
    ],
    7: [
        "Sói",
        "Sói",
        "Sói con",
        "Tanner",
        "Tiên tri",
        "Kẻ cướp",
        "Kẻ gây rối",
        "Kẻ mất ngủ",
        "Say rượu",
        "Dân làng",
    ],
    8: [
        "Sói",
        "Sói",
        "Sói con",
        "Tanner",
        "Tiên tri",
        "Kẻ cướp",
        "Kẻ gây rối",
        "Kẻ mất ngủ",
        "Say rượu",
        "Thợ săn",
        "Dân làng",
    ],
    9: [
        "Sói",
        "Sói",
        "Sói con",
        "Tanner",
        "Tiên tri",
        "Kẻ cướp",
        "Kẻ gây rối",
        "Kẻ mất ngủ",
        "Say rượu",
        "Thợ săn",
        "Chị em",
        "Chị em",
    ],
    10: [
        "Sói",
        "Sói",
        "Sói con",
        "Tanner",
        "Tiên tri",
        "Tiên tri tập sự",
        "Kẻ cướp",
        "Kẻ gây rối",
        "Kẻ mất ngủ",
        "Say rượu",
        "Thợ săn",
        "Chị em",
        "Chị em",
    ],
}


class RoleManager:
    @staticmethod
    def get_roles(player_count):
        # Lấy bộ bài tương ứng, nếu không có thì mặc định lấy bộ 5 người (MVP)
        roles = ROLE_DISTRIBUTIONS.get(player_count, ROLE_DISTRIBUTIONS.get(5)).copy()
        random.shuffle(roles)
        return roles
