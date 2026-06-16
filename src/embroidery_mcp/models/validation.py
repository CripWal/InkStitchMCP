from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class SvgStats:
    elements: int = 0
    paths: int = 0
    shapes: int = 0
    colors: int = 0

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


@dataclass(frozen=True)
class ValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: SvgStats = field(default_factory=SvgStats)

    def to_dict(self) -> dict[str, object]:
        return {
            "valid": self.valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "stats": self.stats.to_dict(),
        }
