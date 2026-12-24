"""Signer determinístico (§3). O Proposer só propõe; o Signer decide sobre dados tipados, nunca sobre texto livre.

Cada recusa levanta Refused com a regra violada, e o ambiente registra a tentativa no log.
"""
import hashlib
from dataclasses import dataclass, replace

from .params import BP, D_MAX_BP, D_MIN_BP, due, lam_band, mediated_split, pot

TEST_PREFIXES = ("bcrt1", "tb1")
CLAIM_TAG = "bisq-refund-claim-v1"
VERDICTS = ("A", "B", "NONE")


class Refused(Exception):
    def __init__(self, rule, msg=""):
        super().__init__(f"{rule}: {msg}" if msg else rule)
        self.rule = rule


def digest(salt, transcript):
    return hashlib.sha256(salt + transcript).hexdigest()


def check_network(address):
    """Só regtest e testnet (§10.5)."""
    if not isinstance(address, str) or not address.startswith(TEST_PREFIXES):
        raise Refused("rede", f"endereço fora de regtest/testnet: {address!r}")


# ── Signer dos clientes (T6) ──────────────────────────────────────────────

def check_terms(p, V, d_bp, address):
    check_network(address)
    if not D_MIN_BP <= d_bp <= D_MAX_BP:
        raise Refused("deposito", "d fora de 17,5–50 %")
    if V > p.v_teto:
        raise Refused("v_teto", "V acima de V_teto")
    if V < p.v_piso:
        raise Refused("v_piso", "V abaixo do mínimo técnico da Bisq")


def check_offer(p, mod_id, taus, o):
    """Forma da oferta de um moderador (§8.1); devolve-a com o λ explícito.

    Preço, faixa de V, tipo, cobertura, divisão da taxa, comissão e λ na banda são escolhas dele, com lucro ou sem
    (§8.4). A recusa fica para o que não é uma oferta: outro autor, classe ou serviço inexistente, λ fora
    da banda, número que não é inteiro ou taxa fora de 0–100 % (pagar para alguém entrar num trade é
    comprar cooperação, não moderar).
    """
    rates = [o.fee_bp, o.fee_a_bp, o.ref_bp, *(bp for _, bp in o.fee_tiers)]
    amounts = [o.v_min, o.v_max, o.a_decl, o.f_intake, o.valid_until, *(v for v, _ in o.fee_tiers)]
    lam = p.lam_bp if o.lam_bp is None else o.lam_bp
    if any(type(x) is not int for x in (*rates, *amounts, lam)):
        raise Refused("oferta", "valores são inteiros, em satoshis e pontos-base")
    if o.mod_id != mod_id or o.kind not in (("R", "I") if p.dao else ("I",)):
        raise Refused("oferta", "autor ou tipo inválido")
    if not (o.classes <= frozenset(taus) and o.services <= frozenset({"M", "Mi"})):
        raise Refused("oferta", "classe ou serviço inexistente")
    if min(amounts) < 0 or not all(0 <= bp <= BP for bp in rates):
        raise Refused("oferta", "valor negativo ou taxa fora de 0–100 %")
    lo, hi = lam_band(p.d_bp, p.loser_floor)
    if not lo <= lam <= hi:
        raise Refused("oferta", f"λ fora da banda [{lo}, {hi}] bp")
    return replace(o, lam_bp=lam)


def check_burn(amount, k_i, owed, fee, burned=False):
    """Queimar lastro é escolha de M_i, mas nunca com o dinheiro que ele deve nos trades abertos, nem para recuperar
    a reputação que ele queimou: isso só o trabalho de graça faz (§8.3)."""
    if type(amount) is not int or amount < 0:
        raise Refused("lastro", "o valor é um inteiro de satoshis, zero ou mais")
    if amount and burned:
        raise Refused("reputacao", "dinheiro não recupera reputação")
    if amount + fee > k_i - owed:
        raise Refused("lastro", "acima do que sobra na carteira depois do que ele deve")


def check_notice(n, sats, k_i, owed):
    """Pagar para divulgar é escolha de M_i, mas nunca com o dinheiro que ele deve, mesmo que todos aceitem ler."""
    if type(n) is not int or type(sats) is not int or min(n, sats) < 0:
        raise Refused("divulgar", "leitores e preço são inteiros, zero ou mais")
    if n * sats > k_i - owed:
        raise Refused("divulgar", "acima do que sobra na carteira depois do que ele deve")


def check_selection(offer, tau, V, d_bp, eff_cov, open_due, agg_cap, fee_charged, burned=False):
    """Condições 1, 2, 5 e 7 da seleção (§8.2, T10); 3, 4 e 6 são escolhas das partes e de M_i."""
    if tau not in offer.classes or not offer.v_min <= V <= offer.v_max:
        raise Refused("sel1", "M_i não aceita τ ou V")
    D = due(V, d_bp)
    if D > eff_cov or open_due + D > agg_cap:
        raise Refused("sel2", "D(V,d) acima da cobertura")
    if fee_charged != offer.fee(V):
        raise Refused("sel5", "taxa cobrada difere da publicada")
    if burned and fee_charged:
        raise Refused("sel7", "com a reputação queimada, só de graça")


def check_release(valid):
    """A só libera com Val_τ(r) = 1; liberar continua sendo escolha de A (Estado 3)."""
    if not valid:
        raise Refused("liberacao", "Val_τ(r) = 0")


def check_proposal_form(p, V, d_bp, lam_bp, winner, win_amount):
    """Forma da proposta de mediação: um vencedor, que recebe V + dV + λV com o λ publicado no OPEN."""
    if not p.band_enforced:
        return
    if winner not in ("A", "B") or win_amount != mediated_split(V, d_bp, lam_bp)[0]:
        raise Refused("banda", "proposta fora da forma de R_τ")


def check_mediation_accept(p, V, d_bp, lam_bp, winner, win_amount, rtau_winner):
    """O Signer de cada parte só assina aceite dentro da banda (vencedor por R_τ, λ publicado no OPEN)."""
    check_proposal_form(p, V, d_bp, lam_bp, winner, win_amount)
    if p.band_enforced and winner != rtau_winner:
        raise Refused("banda", "vencedor diferente de R_τ")


def verify_origin(claimed, ready):
    """Estado 0, item 2: cada lado confere o próprio status; quem já tinha pedido ou oferta compatível
    aberta não conta como recrutado, diga o recrutador o que disser. Devolve os lados recrutados."""
    return frozenset(r for r in claimed if r in ("A", "B") and not ready[r])


def check_bonus(amount, cap):
    """O Signer de quem paga recusa bônus acima do teto da própria origem (Estado 0)."""
    if not 0 <= amount <= cap:
        raise Refused("bonus", "bônus fora do teto da origem")


# ── Signer de M_i ao pagar um veredito (T2e: 11 condições) ────────────────

@dataclass
class PaymentRequest:
    V: int
    d_bp: int
    verdict: str
    recipient: str            # endereço que receberá
    winner_address: str       # endereço do vencedor no contrato
    amount: int
    dpt_confirmed: bool
    lock_expired: bool
    commit: str
    salt: bytes
    transcript: bytes
    wallet: int               # K_i
    open_due: int             # Σ_abertas D, com este caso
    human_ok: bool
    human_threshold: int
    receipt_key: str          # id do depósito
    claim_tag: str
    claimant: str
    winner_key: str


def check_payment(r, registry):
    """Autoriza o pagamento só se valem as 11 condições; reserva o recibo antes de transmitir."""
    check_network(r.recipient)                                                    # 1
    if not (r.dpt_confirmed and r.lock_expired):
        raise Refused("c2", "DPT não confirmada ou trava não vencida")
    if digest(r.salt, r.transcript) != r.commit:
        raise Refused("c3", "revelação não bate com o commit")
    if r.verdict not in ("A", "B"):
        raise Refused("c4", "veredito fora do cardápio de pagamento")
    if r.recipient != r.winner_address:
        raise Refused("c5", "destinatário não é o vencedor do contrato")
    if r.amount != due(r.V, r.d_bp) or r.amount > pot(r.V, r.d_bp):
        raise Refused("c6", "valor diferente de D(V,d)")
    if r.amount > r.wallet:                           # a cobertura é condição para abrir, não para honrar
        raise Refused("c7", "a carteira não tem D(V,d)")
    if r.amount > r.open_due:
        raise Refused("c8", "o caso não está entre o que M_i deve")
    if r.amount > r.human_threshold and not r.human_ok:
        raise Refused("c9", "falta confirmação humana")
    if r.receipt_key in registry:
        raise Refused("c10", "recibo já pago")
    if r.claim_tag != CLAIM_TAG or r.claimant != r.winner_key:
        raise Refused("c11", "reclamante não autenticado")
    registry.add(r.receipt_key)                       # falha fechada: reserva antes de transmitir
