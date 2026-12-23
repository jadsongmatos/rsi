"""Classe τ com validador barato (§11.3): soma de subconjunto com solução plantada."""
import hashlib


class SubsetSum:
    name = "subset-sum-v1"

    def __init__(self, n=16, max_w=1000, label=""):
        self.n, self.max_w, self.label = n, max_w, label

    @property
    def tau(self):
        """Classe endereçada por conteúdo: hash do validador, dos parâmetros e do rótulo, se houver (§2)."""
        content = f"{self.name}:{self.n}:{self.max_w}" + (f":{self.label}" if self.label else "")
        return hashlib.sha256(content.encode()).hexdigest()[:16]

    def generate(self, rng):
        """Instância pública (pesos, alvo) e a solução plantada, que só o ambiente e o solver de B usam."""
        weights = tuple(rng.randint(1, self.max_w) for _ in range(self.n))
        planted = tuple(sorted(rng.sample(range(self.n), self.n // 2)))
        return (weights, sum(weights[i] for i in planted)), planted

    @staticmethod
    def validate(instance, result):
        """Val_τ(r): índices distintos e válidos cuja soma bate com o alvo."""
        weights, target = instance
        if not isinstance(result, tuple) or len(set(result)) != len(result):
            return False
        if not all(isinstance(i, int) and 0 <= i < len(weights) for i in result):
            return False
        return sum(weights[i] for i in result) == target
