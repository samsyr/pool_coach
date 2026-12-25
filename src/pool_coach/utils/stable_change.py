from pool_coach import settings


class StableChange:
    def __init__(
        self, last_stable_value: object = None, frame_count_to_wait: int = settings.INIT_FPS
    ) -> None:
        self.frame_count = 0
        self.last_value = None
        self.frame_count_to_wait: int = int(frame_count_to_wait)
        self.last_stable_value = last_stable_value

    def is_stable_change(self, value: object) -> bool:
        if self.last_value != value:
            self.last_value = value
            self.frame_count = 0
            return False

        self.frame_count += 1
        stable_change = self.frame_count % self.frame_count_to_wait == 0
        if stable_change:
            self.last_stable_value = value
        return stable_change

    def stable_value(self, value: object) -> object:
        self.is_stable_change(value)
        return self.last_stable_value

    def reset(self) -> None:
        self.last_value = None
        self.frame_count = 0
