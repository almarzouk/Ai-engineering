from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class VectorSpace:
    version: str
    dimension: int

    def validate(self, version: str, values: tuple[float, ...]) -> None:
        if version != self.version or len(values) != self.dimension:
            raise ValueError("Incompatible embedding space")
        if not all(isfinite(value) for value in values):
            raise ValueError("Embedding must contain finite values")

if __name__ == "__main__":
    space = VectorSpace("docs-v1", 3)
    space.validate("docs-v1", (1.0, 0.0, 0.5))
    for version, values in [
        ("docs-v2", (1.0, 0.0, 0.5)),
        ("docs-v1", (1.0, 0.0)),
        ("docs-v1", (1.0, float("nan"), 0.5)),
    ]:
        try:
            space.validate(version, values)
        except ValueError:
            continue
        raise AssertionError("Invalid embedding accepted")
    print("embedding contract valid")
