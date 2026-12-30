class CapabilityUnavailable(RuntimeError):
    def __init__(self, name: str, hint: str = "") -> None:
        super().__init__(
            f"القدرة '{name}' غير متاحة على هذه المنصة. "
            f"{hint}".strip()
        )
        self.name = name
