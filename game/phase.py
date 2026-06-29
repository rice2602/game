class PhaseController:
    # Trình tự các phase ban đêm theo đúng thứ tự call-out của bạn
    NIGHT_SEQUENCE = [
        "WEREWOLF", "MINION", "SEER", "APPRENTICE_SEER", 
        "MASONS", "ROBBER", "TROUBLEMAKER", "DRUNK", "INSOMNIAC"
    ]

    @staticmethod
    def get_next_phase(current_phase):
        if current_phase == "LOBBY":
            return "ASSIGN_ROLE"
        if current_phase == "ASSIGN_ROLE":
            return "NIGHT_START"
        
        # Nếu đang ở Night Start, bắt đầu vào danh sách Night Sequence
        if current_phase == "NIGHT_START":
            return PhaseController.NIGHT_SEQUENCE[0] if PhaseController.NIGHT_SEQUENCE else "DAY"
        
        # Nếu đang trong chuỗi ban đêm, tìm phase tiếp theo
        if current_phase in PhaseController.NIGHT_SEQUENCE:
            current_index = PhaseController.NIGHT_SEQUENCE.index(current_phase)
            if current_index < len(PhaseController.NIGHT_SEQUENCE) - 1:
                return PhaseController.NIGHT_SEQUENCE[current_index + 1]
            else:
                return "DAY" # Hết đêm chuyển sang thảo luận sáng
        
        return "LOBBY"