class NightActionEngine:
    @staticmethod
    def process_action(room, session_id, action_type, targets):
        """
        Xử lý hành động ban đêm của từng vai diễn.
        Trả về: (success, result_message_or_dict)
        """
        player = room.players.get(session_id)
        if not player:
            return False, "Không tìm thấy người chơi!"

        username = player["username"]

        if action_type == "WEREWOLF":
            # Nếu là Sói đơn độc (Lone Wolf), được xem 1 lá bài ở giữa
            if len(targets) == 1:
                try:
                    center_idx = int(targets[0])
                    if 0 <= center_idx < len(room.center_cards):
                        role = room.center_cards[center_idx]
                        msg = f"Bạn đã xem lá bài ở giữa thứ {center_idx + 1} và thấy đó là: {role}."
                        room.logs.append(f"Sói đơn độc {username} đã xem lá bài ở giữa thứ {center_idx + 1}.")
                        return True, {"message": msg, "revealed": {f"center_{center_idx}": role}}
                    else:
                        return False, "Vị trí bài ở giữa không hợp lệ."
                except (ValueError, IndexError):
                    return False, "Thông tin lá bài ở giữa không hợp lệ."
            return False, "Sói không thể thực hiện hành động này."

        elif action_type == "SEER":
            # Tiên tri: Xem 1 bài người chơi khác hoặc 2 bài ở giữa
            if len(targets) == 1:  # Xem bài 1 người chơi khác
                target_sid = targets[0]
                target_player = room.players.get(target_sid)
                if not target_player or target_sid == session_id:
                    return False, "Người chơi mục tiêu không hợp lệ."
                
                role = target_player["current_role"]
                msg = f"Bạn đã xem bài của {target_player['username']} và thấy đó là: {role}."
                room.logs.append(f"Tiên tri {username} đã xem bài của {target_player['username']}.")
                return True, {"message": msg, "revealed": {target_sid: role}}

            elif len(targets) == 2:  # Xem 2 lá bài ở giữa
                try:
                    idx1 = int(targets[0])
                    idx2 = int(targets[1])
                    if 0 <= idx1 < len(room.center_cards) and 0 <= idx2 < len(room.center_cards) and idx1 != idx2:
                        role1 = room.center_cards[idx1]
                        role2 = room.center_cards[idx2]
                        msg = f"Bạn đã xem 2 lá bài ở giữa: Lá thứ {idx1+1} là {role1}, Lá thứ {idx2+1} là {role2}."
                        room.logs.append(f"Tiên tri {username} đã xem lá bài ở giữa thứ {idx1+1} và thứ {idx2+1}.")
                        return True, {"message": msg, "revealed": {f"center_{idx1}": role1, f"center_{idx2}": role2}}
                    else:
                        return False, "Vị trí bài ở giữa không hợp lệ."
                except (ValueError, IndexError):
                    return False, "Thông tin lá bài ở giữa không hợp lệ."
            return False, "Số lượng mục tiêu của Tiên tri không hợp lệ."

        elif action_type == "APPRENTICE_SEER":
            # Tiên tri tập sự: Xem 1 lá bài ở giữa
            if len(targets) == 1:
                try:
                    center_idx = int(targets[0])
                    if 0 <= center_idx < len(room.center_cards):
                        role = room.center_cards[center_idx]
                        msg = f"Bạn đã xem lá bài ở giữa thứ {center_idx+1} và thấy đó là: {role}."
                        room.logs.append(f"Tiên tri tập sự {username} đã xem lá bài ở giữa thứ {center_idx+1}.")
                        return True, {"message": msg, "revealed": {f"center_{center_idx}": role}}
                    else:
                        return False, "Vị trí bài ở giữa không hợp lệ."
                except (ValueError, IndexError):
                    return False, "Thông tin lá bài ở giữa không hợp lệ."
            return False, "Tiên tri tập sự chỉ được xem chính xác 1 lá ở giữa."

        elif action_type == "ROBBER":
            # Kẻ cướp: Tráo bài với 1 người và xem bài mới của mình
            if len(targets) == 1:
                target_sid = targets[0]
                target_player = room.players.get(target_sid)
                if not target_player or target_sid == session_id:
                    return False, "Người chơi mục tiêu không hợp lệ."

                # Thực hiện tráo đổi
                my_role = player["current_role"]
                target_role = target_player["current_role"]
                
                player["current_role"] = target_role
                target_player["current_role"] = my_role

                msg = f"Bạn đã cướp bài của {target_player['username']} và trở thành: {target_role}."
                room.logs.append(f"Kẻ cướp {username} đã tráo bài với {target_player['username']}.")
                return True, {"message": msg, "revealed": {"self": target_role}}
            return False, "Kẻ cướp phải chọn chính xác 1 người chơi."

        elif action_type == "TROUBLEMAKER":
            # Kẻ gây rối: Tráo bài của 2 người khác (không xem)
            if len(targets) == 2:
                tsid1, tsid2 = targets[0], targets[1]
                tp1 = room.players.get(tsid1)
                tp2 = room.players.get(tsid2)
                
                if not tp1 or not tp2 or tsid1 == session_id or tsid2 == session_id or tsid1 == tsid2:
                    return False, "Hai người chơi mục tiêu không hợp lệ."

                # Thực hiện tráo đổi
                r1 = tp1["current_role"]
                r2 = tp2["current_role"]
                
                tp1["current_role"] = r2
                tp2["current_role"] = r1

                msg = f"Bạn đã tráo bài của {tp1['username']} và {tp2['username']} thành công!"
                room.logs.append(f"Kẻ gây rối {username} đã tráo bài của {tp1['username']} và {tp2['username']}.")
                return True, {"message": msg}
            return False, "Kẻ gây rối phải chọn chính xác 2 người chơi khác."

        elif action_type == "DRUNK":
            # Say rượu: Tráo bài của mình với 1 lá bài ở giữa (không xem)
            if len(targets) == 1:
                try:
                    center_idx = int(targets[0])
                    if 0 <= center_idx < len(room.center_cards):
                        my_role = player["current_role"]
                        center_role = room.center_cards[center_idx]
                        
                        player["current_role"] = center_role
                        room.center_cards[center_idx] = my_role

                        msg = f"Bạn đã tráo bài của mình với lá bài ở giữa thứ {center_idx+1}."
                        room.logs.append(f"Say rượu {username} đã tráo bài của mình với lá bài ở giữa thứ {center_idx+1}.")
                        return True, {"message": msg}
                    else:
                        return False, "Vị trí bài ở giữa không hợp lệ."
                except (ValueError, IndexError):
                    return False, "Thông tin lá bài ở giữa không hợp lệ."
            return False, "Say rượu phải chọn chính xác 1 lá ở giữa."

        return False, "Vai diễn này không có hành động ban đêm chủ động."
