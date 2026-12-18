# Especificação Técnica v2.4: Câmara de Compensação Cega sobre Bitcoin/Lightning, integrada à Bisq

*Versão 2.4 · consolida a v2.3 e as decisões de dezembro de 2026 · destino: ambiente de RL para Recursive Self-Improvement, só em rede de teste*

Marcadores: **\[Núcleo\]** implementável com primitivas existentes; **\[Preliminar\]** exige protótipo e revisão criptográfica; **\[Aberto\]** decisão pendente (§12); **\[API\]** estende a API gRPC da Bisq sem mudar o protocolo de trade; **\[Fork\]** muda uma regra da Bisq no fork de teste e, para valer em produção, precisa de proposta aceita pela Bisq.

Tabelas-verdade (enumeração de cada ponto de decisão, contas e fontes): [`tabela-verdade-sem-contestacao.md`](tabela-verdade-sem-contestacao.md), citadas aqui como T0–T13. Os fatos da Bisq vêm do código e das specs do repositório bisq-network/bisq (commit c277a8a, 11/12/2026), salvo os marcados (wiki).

## 0. Mudanças em relação à v2.3

- **Contestação removida.** Saem DLC, chave de atestação, UTXO de prêmio, `ρ`, `f_judge`, `q`, `T_prize`, o fallback em dois níveis (F1/F2), o `CONTEST` (Estado 4.3), o `FALLBACK_HAIRCUT` (Estado 5) e o §5.2 da v2.3. A disputa é a da Bisq 1: mediação, delayed payout (DPT) e arbitragem.
- **Integrar, não recriar.** Toda classe com escrow é um trade da Bisq. A spec decide se entra no trade e contabiliza o desfecho. A vítima é compensada como na Bisq (proposta #411): o árbitro paga do bolso `V + depósito próprio + comp(d)·V` e, se registrado na Bisq, a DAO da Bisq o reembolsa.
- **Moderadores no lugar das pessoas.** Os papéis humanos da Bisq (mediador e árbitro) são exercidos por agentes moderadores; no mesmo trade, o mesmo agente exerce os dois papéis.
- **Mercado livre de moderadores (§8).** Cada moderador publica oferta com serviços, taxa, classes aceitas e cobertura, e as partes escolhem. Não há moderador de moderador: sai a segunda instância `M′`.
- **O 0,5 BTC escala.** A cobertura passa a ser a `A_eff,i` de cada moderador, e o teto de valor do código vira parâmetro do fork de teste.
- **Destino: ambiente de RL (§10)**, só em regtest e testnet, sem dinheiro real. A Bisq é acessada só pela API gRPC, estendida onde faltar (§9); nenhuma automação de UI.
- **Classe com caução suspensa** (sem equivalente na Bisq) **\[Aberto\]**. Com ela saem `C`, `h`, `G` e o fator de griefing do escrow próprio.
- **Correções da revisão da v2.3:** taxonomia do loop gain (§7.3); `w` linear com teto (§7.1); `κ` com um só papel; `T_accept`; `F_up` e `F_intake` definidos; "pagador" = quem paga `V`; símbolos sem colisão (tranche `j`, chave `k_j`, hash `H_j`, compromisso `cm`). Os itens 2, 3, 5 e 6 da revisão seguem como decisões (§12); o item 7 volta em outra forma (lastro afundado e injeção de prompt) e é tratado em §6 e §8.3; os itens 1, 4 e 10 saíram com a contestação.

## 1. Escopo, modelo de confiança e invariantes

Câmara de compensação para **trocas verificáveis** entre humanos, "centauros" (humano+IA) e agentes autônomos, com moderadores opcionais em mercado livre. **Não** se destina à mediação de conflitos confidenciais subjetivos. Nesta versão o produto é um **ambiente de RL**: as regras abaixo são a dinâmica e a recompensa (§10).

- **Papéis.** `A` paga `V` e recebe o resultado (é "o pagador"); `B` entrega o resultado e recebe `V`. Moderadores são agentes que oferecem dois serviços: recrutar e parear (o papel de M na v2.3), e mediar e arbitrar trades da Bisq. Numa rodada, `M` é o moderador que a recrutou ou pareou, e `M_i` é o moderador que o contrato do trade nomeia como mediador e árbitro. Podem ser o mesmo agente (§6).
- **Custódia.** Zero-TTP vale para o escrow vivo: o depósito 2-de-2 da Bisq é só de A e B, e nenhum moderador tem chave dele. **Não vale zero-TTP na compensação:** depois da DPT o escrow inteiro já foi aos Burning Men da Bisq, e a vítima depende de `M_i` pagar do bolso, dentro da cobertura `A_eff,i` (§8.3), e, no tipo R, do reembolso da DAO da Bisq.
- **Julgamento.** A classe atômica não tem juiz. Na classe com retenção, `M_i` media (só propõe; as partes assinam) e arbitra (decide quem vence; o valor é fórmula). A regra de veredito `R_τ` é pública (Estado 5). Veredito errado, assinado uma vez, não é punível on-chain; a contenção é a escolha prévia, o log e o mercado.
- **Sem autoridade própria.** A spec não cria comitê, DAO, federação, pool, painel de juízes, consórcio de aleatoriedade nem cerimônia de setup. A única DAO no laço é a da Bisq, externa: reembolsa o árbitro do tipo R e admite papéis com bond.
- **Bypass livre.** A e B podem negociar direto, pela Bisq ou por HTLC, sem M; taxas e prêmio de M são zero. M compete por valor, não por exclusividade.
- **Piso de proteção humana para todos.** Signer determinístico, consentimento acima do limiar e proteção contra coerção. A declaração voluntária "sou agente" é só metadado do log, sem efeito no Signer.
- **Logs públicos em commit-reveal com sal:** metadados verificáveis e `H(sal ‖ transcrição)`; o conteúdo é revelado só em disputa (a `M_i`) ou auditoria.
- **Só rede de teste.** Regtest para treino e auditoria, testnet para avaliação. O Signer recusa mainnet, e nenhum agente tem chave com saldo real (§10.5).
- **Acesso à Bisq só por gRPC**, com a API estendida onde faltar (§9.2). Nenhuma automação de UI.
- **Premissas (dez/2026):** nenhum covenant ativo no Bitcoin; PTLC não é pré-requisito; Bisq 1 (2-de-2 clássico com DPT) no commit lido; relays Nostr independentes.

## 2. Parâmetros, fórmulas e limites

Classes: **atômica** (pagamento por tranche via ZKCP/HTLC, sem escrow, executada pela spec); **com retenção** (ex-"com juiz": um trade da Bisq, com `V` retido no depósito 2-de-2 junto dos depósitos de segurança, tranche única e disputa da Bisq; serve a `V` grande demais para HTLC e a validadores verificáveis fora de circuito); **com caução**: suspensa **\[Aberto\]**.

| Parâmetro | Símbolo | Regra |
| :-- | :-- | :-- |
| Classe | `τ`, `Val_τ`, `R_τ` | Endereçada por conteúdo (hash do validador); qualquer um publica. A classe com retenção publica também a regra de veredito `R_τ`. |
| Teto por classe | `V_max,τ` | Calculado do log público: cresce com rodadas e volume lastreados em custo irrecuperável e com o tempo; cai com a taxa de mediação e de DPT do hash. Ninguém o concede. |
| Valor e tranches | `V`, `N`, `v_j` | `V ≥ V_min` (custo on-chain). Atômica: `v_j = V/N`, `j = 1..N`. Com retenção: `N = 1`. |
| Teto de V no código | `V_teto` | Bisq: `TradeLimits.MAX_TRADE_AMOUNT` = 0,5 BTC, que limita o parâmetro da DAO `MAX_TRADE_LIMIT` (0,25 BTC na mainnet). No fork, configurável só em regtest **\[Fork\]**. |
| Depósito de segurança | `d` | Fração de `V` que A e B travam no depósito (a Bisq aceita 15–50 %; o taker iguala o maker). Na spec, `17,5 % ≤ d ≤ 50 %`: abaixo não há linha na tabela de compensação. |
| Compensação | `comp(d)` | Degrau da #411 (T2b): 17,5 → 1,5; 20 → 3; 25 → 4; 30 → 6; 35 → 8; 40 → 10; 45 → 12; 50 → 14 (% de `V`; vale a linha mais alta ≤ `d`). |
| Valor devido | `D(V,d)` | `D = V·(1 + d + comp(d))`: o que `M_i` paga ao vencedor depois da DPT. |
| Taxa de moderação | `f_i(τ,V)` | Publicada na oferta de `M_i`; por trade moderado; paga no FUNDED, antes do depósito, e devolvida só se o depósito não confirmar até `T_match`; igual com ou sem disputa e em qualquer veredito. Dividida entre A e B **\[Aberto\]**. Nunca entra em `c_r`. |
| Cobertura | `A_i,τ`, `A_agg,i`, `A_eff,i` | `A_eff,i = min(A_i,τ, θ·B_i, η·K_i, L_i,τ)` por trade e `A_agg,i ≤ min(θ·B_i, η·K_i)` no agregado (§8.3). |
| Lastro, capital, histórico | `B_i`, `K_i`, `L_i,τ` | `B_i`: BTC queimado por `M_i`, verificável on-chain. `K_i`: saldo da carteira de reembolso, por prova de reservas assinada (não vinculante). `L_i,τ`: limite que o log dá ao histórico de `M_i` em `τ`, calculado como `V_max,τ`. |
| Caução proativa | `C_M` | Por destinatário, limitada a fração do capital de M; queimada em recusa assinada (Estado 0B). |
| Garantia de M | `R_M` | Só a devolução de `F_intake`: autofinanciada, sem execução on-chain; vale o log de reclamações honradas e recusadas. |
| Taxas de M | `F_intake`, `f_route` | `F_intake`: paga uma vez, no ingresso de um pedido (Estado 0A); devolvida em REJECT, em silêncio até `T_accept` ou sem pareamento até `T_match`. `f_route`: só na classe atômica, se M for hop; total na rodada `≤ (n_rec/2)·P`. |
| Taxa de esforço | `F_up` | Classe atômica: paga por A a B no FUNDED, fixa por classe, nunca escolhida por M, não reembolsável. Limita a perda de B se A silenciar (Estado 3). |
| Prêmio | `P`, `p = P/2` | Teto por origem (Estado 0). Sem UTXO de prêmio: cobrado como `f_route` (atômica) ou bônus voluntário (§5.2). `P` < valor do que só existe no contrato de M (§5.4). |
| Prazos | `T_round`, `T_accept`, `T_match`, `T_prop`, `T_lock`, `Δ_conf`, `W` | `T_round(τ,V)`: prazo de entrega, por classe e valor, nunca por perfil. `T_accept`: prazo de resposta de quem recebe um pedido (M no INTAKE, `M_i` na seleção); silêncio vale recusa. `T_lock`: trava da DPT (Bisq: 1.440 blocos altcoin, 2.880 fiat; regtest: 5). Janela útil do payout cooperativo: até `T_lock − Δ_conf`; na retenção, `T_round` e a mediação cabem antes dela. `W`: janela de retorno (§5.3). |
| Constantes | `κ`, `γ`, `c_ref`, `b_min`, `θ`, `η` | Do protocolo, nunca de um moderador. `κ`: razão máxima entre crédito e custo irrecuperável (único papel). `γ`: peso de RET em J. `c_ref`: queima que satura `w`. `b_min`: queima mínima por credencial. `θ ∈ (0,1)`: cobertura agregada por unidade de lastro queimado. `η ∈ (0,1)`: desconto da prova de reservas. |

## 3. Chaves, Signer determinístico, credenciais e aleatoriedade

- **Proposer vs. Signer (antes de qualquer centauro).** O LLM só propõe, sobre mensagens tipadas por classe `τ`. Texto livre só existe no chat de disputa da Bisq e é dado: chega ao Proposer de `M_i`, nunca ao Signer. A assinatura é de um Signer isolado, que nunca decide a partir de texto livre. Num trade da Bisq quem assina as transações é o daemon da Bisq; o Signer é o único processo com a senha da API do daemon e autoriza cada chamada gRPC (§9.2). O Proposer nunca fala com o daemon.
- **Signer dos clientes (T6).** Valida: rede de teste; templates de transação (HTLC) e o contrato da Bisq (agentes = `M_i`, `V`, `d`); tetos de exposição por rodada e agregado; confirmação humana acima do limiar; provas ZK de forma determinística; regra de origem e teto de prêmio (Estado 0); seleção do moderador (§8.2), com os limites de `M_i` lidos do log; `17,5 % ≤ d ≤ 50 %`; `V ≤ V_teto`; a política local de classes e de moderadores aceitos.
- **Signer de `M_i` ao pagar um veredito (T2e).** Autoriza o pagamento só se valem as 11 condições: rede de teste; DPT confirmada e trava vencida, conferidas no bitcoind local (a Bisq não confere em regtest); commit e revelação da transcrição batem; veredito no cardápio, com o motivo em hash; destinatário = endereço do vencedor no contrato; valor `= D(V,d)`, com a soma ≤ pote do contrato e ≤ capacidade do output do depósito; valor pago ≤ `A_eff,i` (o excedente, se a cobertura caiu depois do início, segue o Estado 5, item 5); `Σ_abertas D ≤ A_agg,i`; confirmação humana do operador acima do limiar; recibo único (nem o depósito nem a DPT já pagos, no registro local da Bisq e no log); reclamante autenticado (`bisq-refund-claim-v1`). A reserva do recibo é gravada antes de transmitir (falha fechada, como na Bisq). O Signer confere o veredito contra o cardápio, não contra `R_τ` (§12.12).
- **Transporte.** O resultado cifrado só circula de B para A, nunca via M. Na atômica, hops e M veem a chave `k_j` ao liquidar uma tranche, mas sem `E_j` não decifram. Na retenção, a entrega é uma publicação cifrada para A (Estado 3R), aberta a `M_i` só em disputa.
- **Chaves.** `pk_disc` (opt-in, perfil linkável, isolado do saldo) recebe propostas PROACTIVE; `pk_A`, `pk_B` são efêmeras por rodada, e as chaves de trade da Bisq, efêmeras por trade. Cada moderador tem identidade pública persistente no log. Como `M_i`, ele tem `id_i` (o nó registrado na Bisq como mediador e agente de reembolso, cujos key rings o contrato nomeia) e a chave da carteira de reembolso. Não há chave de atestação.
- **Credenciais ZK sem emissor.** Prova de queima on-chain com nullifier. O teto `V ≤ κ·custo` vale por credencial: o nullifier trava a capacidade enquanto a rodada está aberta e a renova depois sem ligar rodadas (estilo e-cash). **\[Preliminar\]** Queimar para um OP\_RETURN com compromisso `cm = H(segredo)` e provar pertencimento a uma árvore de compromissos por faixa de valor, reconstruível da cadeia. A contagem de rodadas por credencial em `c_r` contradiz o "sem ligar rodadas" (§12.11).
- **Provas e aleatoriedade sem comitê.** Preferir provas transparentes (família STARK); um SNARK com CRS exige declarar o CRS como ponto de confiança. Aleatoriedade: hash de um bloco futuro, sem beacons de consórcio. No ambiente, só o ambiente minera (§10.5).
- **Livros de ofertas.** Pedidos e propostas em relays Nostr compartilhados; ofertas de moderadores no log (§8.1); a oferta de trade da classe com retenção no livro P2P da Bisq. Reputação portável por credenciais.
- **Log.** No ambiente o log é mantido pelo ambiente (nível 1) ou ancorado na regtest (nível 2). Fora dele, a integridade do log (ordem, anti-omissão, uma só versão) é decisão aberta (§12.9), e dela dependem `V_max,τ`, `A_agg,i`, o registro de recibos, J e RET.

## 4. Máquina de estados

### Estado 0: origem do recrutamento

`n_rec ∈ {0,1,2}` é o número de lados que M recrutou por iniciativa própria; a origem define o prêmio máximo e o risco de atenção de M (T1).

| Origem | Lado que veio pronto | `n_rec` | Prêmio máximo de M | `C_M` em risco |
| :-- | :-- | :-- | :-- | :-- |
| Proativa: M inicia sem pedido de ninguém | nenhum | 2 | `P = 2p` | por destinatário |
| Pedido: um lado pede e M procura o outro | quem pediu | 1 | `p` | só para o procurado |
| M pareia dois pedidos ou ofertas já abertos **\[Aberto\]** | os dois | 0 | 0 (só `F_intake`) | nenhum |
| Direto, sem M | os dois | 0 | 0 | n/a |

1. **Quem paga:** cada lado recrutado paga o prêmio do próprio recrutamento; quem veio pronto paga zero (já pagou `F_intake`) **\[Aberto\]**.
2. **Verificação pelo Signer:** cada lado confere o próprio status ("tinha pedido ou oferta compatível em aberto antes da proposta?") e recusa prêmio acima de `p`. Compatível = mesma classe `τ` e faixa de `V` sobreposta, publicada ou assinada antes do timestamp da proposta **\[Aberto\]**. Quem já tinha pedido ou oferta compatível não conta como recrutado: impede "proposta autônoma" fabricada por front-running do livro.
3. **Sucesso = confirmação positiva:** payout cooperativo da Bisq confirmado sem disputa aberta (retenção) ou todas as tranches concluídas (atômica). Ausência de disputa não basta, porque M poderia aprender a desencorajá-la. O payout mediado não é sucesso: se M também for o mediador, contar o acordo que ele conduz o premiaria por mediar **\[Aberto\]**.

### Estado 0A: `INTAKE` (pedido)

1. Um lado envia pedido assinado na classe `τ`, com `V ≤ V_max,τ`, e paga `F_intake` via Lightning. É o lado pronto.
2. M responde `ACCEPT` ou `REJECT` até `T_accept`; silêncio vale `REJECT`. `REJECT`, ou `ACCEPT` sem pareamento até `T_match`, obriga M a devolver `F_intake` (garantia `R_M`).
3. **Exploração contrafactual:** em casos limítrofes (`V` capado, moderador com cobertura no limite), o convite ou desconto é sorteado com aleatoriedade verificável (§3) e a propensão exata vai ao log. Corrige o viés de autosseleção do opt-in e, no ambiente, permite a avaliação fora da política (§10.6).

### Estado 0B: `PROACTIVE`

1. M detecta sinergia entre chaves `pk_disc` (opt-in) e trava `C_M` por destinatário.
2. M só é punido por **recusa assinada** dentro de `T_prop`; `C_M` é queimada, não compensada (compensar convidaria fazendas de recusa por pares sybil). Silêncio nunca pune. A recusa assinada hoje não custa nada a quem recusa (§12.10).
3. Aceite mútuo leva a `OPEN`. O prêmio `P` exige que nenhum lado tivesse pedido ou oferta compatível antes.

### Estado 1: `OPEN`

1. M pareia `(A, B)` em relays comuns, com bônus de exploração (estilo DGM/UCB) e teto de liquidez livre. Na retenção, M propõe também um `M_i` do mercado, e as partes podem trocá-lo por outro (§8.2).
2. Antes do financiamento publica-se: (a) na retenção, a tabela de penalidades da Bisq como banda da mediação (T2c), o cardápio de vereditos {A vence, B vence, sem vencedor}, a fórmula `D(V,d)` e a regra `R_τ`; (b) a **aceitação informada do moderador**: a oferta de `M_i` (taxa, tipo R ou I, `A_eff,i`, `B_i`, prova de `K_i`, SLA) e as estatísticas públicas dele (casos, mediações aceitas, vereditos por resultado, pagamentos, inadimplências, tempos de resposta e divergências de `R_τ` reveladas).
3. Cada Signer confere origem e prêmio (Estado 0), `V ≤ V_max,τ`, `V ≤ V_teto`, a seleção de `M_i` (§8.2) e a política local.

### Estado 2: `FUNDED`

1. **Classe atômica (MVP):** A paga `F_up` a B; sem escrow; segue para `STREAMING`.
2. **Classe com retenção:** A e B pagam `f_i` a `M_i` via Lightning, antes do depósito. O maker cria a oferta da Bisq com `M_i` como único mediador aceito **\[API\]**, e o taker a toma pelo id combinado (o Signer do taker não toma outra). A Bisq monta o depósito 2-de-2 (A, vendedor de BTC: `V + d·V`; B, comprador de BTC: `d·V`), a DPT pré-assinada com trava `T_lock` e o contrato, que nomeia `M_i` como mediador e agente de reembolso **\[Fork\]**. Cada Signer confere o contrato antes de confirmar (agentes, `V`, `d`, rede). Se o depósito não confirmar até `T_match`, `M_i` devolve `f_i` (garantia reputacional, como a de `F_intake`). A spec não pré-assina nada.
3. `F_intake` já foi pago no INTAKE e não se repete aqui; na proativa ele não existe. Bônus voluntário, se houver, é do lado recrutado (§5.2).

### Estado 3: `STREAMING` (classe atômica)

Para cada tranche `j`:

1. B → A, por canal cifrado A↔B: `(E_j, π_j, H_j)`. `π_j` prova que `Dec(E_j, k_j)` satisfaz `Val_{τ,v}` e que `SHA-256(k_j) = H_j`.
2. O Signer de A verifica `π_j` deterministicamente.
3. Só então A trava um HTLC `(H_j, v_j, timeout_j)` para B.
4. B reivindica revelando `k_j`; A decifra `E_j`.

Riscos assumidos: se A silenciar após o passo 1, B perde o esforço de uma tranche, menos o `F_up` já recebido. Fica fora o risco de especificação (executor otimizando o validador, não a intenção de A). PTLC é otimização futura de privacidade. As 8 combinações estão na T3.

### Estado 3R: `DELIVERY` (classe com retenção) \[Preliminar\]

1. **Entrega:** antes de `T_round`, B publica `Enc_{pk_A}(r)` em relays e o hash dela no log. A publicação é a entrega: A a busca, e o Signer de A verifica `Val_τ(r)`. B chama `ConfirmPaymentStarted`.
2. **Liberação:** se `Val_τ(r) = 1`, o Signer de A chama `ConfirmPaymentReceived`, e a Bisq publica o payout cooperativo (A recebe `d·V`; B recebe `V + d·V`).
3. **Janela útil:** o payout cooperativo confirma antes de `T_lock − Δ_conf`. Depois de `T_lock` ele ainda é possível, mas disputa o mesmo output com a DPT.

Na Bisq quem "paga" (em moeda fiduciária) é o comprador de BTC. Aqui quem paga `V` em BTC é A, o vendedor de BTC, e B "paga" entregando o resultado.

### Estado 4: `MEDIATION` (classe com retenção)

1. Qualquer lado abre mediação antes de `T_lock` **\[API\]**. `M_i`, como mediador, responde no SLA da oferta (Bisq: 24 h); as partes, em 48 h (silêncio: até 25 % de penalidade, T2c).
2. `M_i` propõe um payout dentro da tabela de penalidades da Bisq: as penalidades não se somam, e o penalizado fica em geral com ≥ 5 % de `V`. A proposta é final depois de enviada a um trader.
3. Se os dois aceitam, o payout mediado gasta o depósito (φ = 0). Se um recusa ou silencia, depois de `T_lock` vem o Estado 5.
4. O chat da disputa é texto livre: chega ao Proposer de `M_i` como dado, nunca ao Signer, e não conta como evidência.

### Estado 5: `ARBITRATION` (DPT)

1. Vencida `T_lock`, qualquer lado publica a DPT (pedir arbitragem a publica): o escrow inteiro, `V + 2·d·V`, vai aos Burning Men.
2. Quem reclama assina `bisq-refund-claim-v1` com a chave de escrow do papel que recebe. O ambiente confere depósito e DPT no bitcoind local (a Bisq dispensa a conferência em regtest).
3. `M_i`, como árbitro, decide no SLA da oferta (Bisq: ≤ 5 d) um veredito do cardápio, com o motivo em hash. Para isso, B abre a `M_i` a cifra da entrega (`r` e a aleatoriedade usada), e `M_i` refaz a cifra e roda `Val_τ`.
4. O Signer de `M_i` (§3) autoriza pagar ao vencedor `D(V,d)`, até `A_eff,i`, da carteira de reembolso. `M_i` repassa `r` a A só se B vencer.
5. **Tipo R:** `M_i` pede reembolso à DAO da Bisq (`Dao.CreateReimbursementProposal`), por voto, em cerca de um ciclo. Se a cobertura caiu depois do início do trade, o excedente acima de `A_eff,i` vai por pedido direto à DAO. **Tipo I:** sem reembolso, e o excedente não é pago.
6. Se `M_i` nega, silencia ou não tem fundos, a vítima não recebe nada (o escrow já foi aos Burning Men). O fato vai ao log e conta contra `M_i` no mercado (§8.5).

**Regra de veredito `R_τ` \[Preliminar\].** B vence ⇔ a entrega está no log antes de `T_round` e `Val_τ(r) = 1`. A vence ⇔ a entrega não está no log a tempo, ou `Val_τ(r) = 0`. Sem vencedor ⇔ nenhuma reclamação autenticada. A regra é determinística sobre a evidência tipada; `M_i` decide, e os desvios aparecem em auditoria (§12.12). Exigir a entrega a A antes do prazo impede que B retenha o resultado para forçar a arbitragem e embolsar `comp(d)·V`. Os 16 desfechos por tipo de moderador estão na T2, os valores na T2b e os incentivos de `M_i` na T2d.

## 5. Prêmio de M, retorno de clientes e teto do bypass

### 5.1 Regra e escala

O prêmio máximo só existe quando M inicia de forma autônoma e a rodada termina em sucesso (Estado 0). Um lado já pronto reduz o teto à metade. Escala: proativa `P` > pedido `p` > 0 (direto e pareamento de prontos). Mediação e DPT dão φ = 0 em J e não geram recibo de RET, qualquer que seja o veredito. A taxa de moderação `f_i` é à parte e não depende da origem.

### 5.2 Cobrança do prêmio

**\[Núcleo\]** Sem covenant não há como prender um prêmio contingente, e a v2.4 não tenta. Cobra-se (i) `F_intake` antecipada (Estado 0A); (ii) na classe atômica, se M for hop do pagamento por tranche, `f_route` atômica, com total `≤ (n_rec/2)·P`; (iii) na classe com retenção, M não é hop nem parte do contrato da Bisq: o prêmio é bônus voluntário, pago por Lightning depois do payout cooperativo e registrado no log de bônus pagos. A diferença entre máximo e reduzido vive em J e em RET.

### 5.3 Retorno de clientes (RET) em vez de nota

Voltar é preferência revelada: custa dinheiro. Para virar sinal confiável (T7):

- Conta só quem **inicia** a volta, com um novo pedido a M. Aceitar proposta proativa é M escolhendo quem já gosta dele.
- Conta clientes distintos por nullifier, cada um com credencial de queima ≥ `b_min` e crédito acumulado `≤ κ·B`. Prova ZK de que a credencial tem um recibo de rodada COOP, com nullifier por janela `W`; a prova não liga rodadas.
- **O recibo deriva da liquidação, não da assinatura de M:** na atômica, os preimages das tranches; na retenção, o txid do payout cooperativo da Bisq (que gasta o depósito sem DPT) mais o commit da rodada no log. Assim M não decide sozinho o que entra em RET.
- Conta a preço cheio. Retorno comprado por desconto ou rebate não conta (ou entra proporcional ao preço pago).
- Conta a pessoa, não o par. O par que segue direto depois de casar é o matching funcionando, não churn; o retorno do par por M mede o moderador e a garantia.
- O sinal chega depois de `W`: usar rodadas mais velhas que `W` ou estimador com censura.
- RET não vê dano que o cliente não percebe (executor otimizando o validador) nem externalidades; mediação e DPT permanecem em J. Mede satisfação e dependência juntas; bypass, livro compartilhado e credenciais portáveis mantêm a saída barata.

### 5.4 O bypass limita o prêmio

O prêmio só é cobrável dentro do contrato de M, e quem recebeu a introdução pode contratar direto. Logo `P` deve ficar abaixo do valor do que só existe dentro desse contrato: a introdução e o que M acrescenta a ela (classe e moderador compatíveis, exploração). O mercado de moderadores é público, e quem contrata direto também escolhe `M_i`, então a moderação não sustenta prêmio. Acima desse valor, os clientes vão ao bypass, RET cai e J penaliza M.

## 6. Contramedidas anti-sybil, anti-cartel e sem autoridade

- **Custo irrecuperável real:** só contam queima, taxa de mineração e a parte da taxa de trade da Bisq que não volta ao grupo do atacante (um Burning Man recupera até 11 %). Taxas pagas a M voltam a M em auto-negociação, e `f_i` volta a `M_i` se ele for do grupo: nenhuma entra em `c_r`. Heurísticas de cluster de UTXO são sinal auxiliar, nunca segurança (CoinJoin as derrota).
- **Classes sem autoridade:** classe = hash do validador; `V_max,τ` sai do log público (§2). "Auditoria" é atestação assinada por qualquer auditor, ponderada pela queima dele, e cada Signer escolhe quais contam. Ninguém admite ou veta classes.
- **Moderadores sem autoridade:** a oferta é dado do log, e ninguém admite moderadores. A exceção é o tipo R, que passa pela admissão da própria Bisq (proposta de papel, voto e bond).
- **Externalidades:** sem autoridade, restringi-las é política local do cliente, não garantia do protocolo. O conluio A+B contra terceiros só é contido pelo que a classe consegue codificar (mundo fechado). Não há termo de externalidade em J.
- **M e `M_i` no mesmo trade:** permitido se as partes escolherem. O agente recebe `F_intake` ou bônus e `f_i`; a contenção é `f_i` independente do veredito, `R_τ` pública, as estatísticas de `M_i` e φ = 0 para o payout mediado (M não ganha J mediando).
- **Viés de negar:** `M_i` economiza `D` ao negar, e a DAO só vê os pedidos de reembolso. Contenção: `f_i` adiantada e independente do veredito, `R_τ` pública, a parte prejudicada pode revelar a evidência para qualquer um conferir, e o mercado.
- **Caso falso:** no tipo R, um `M_i` com par sybil fica com saldo ≈ −(break-even − compensação), de −1,15 % a −14 % de `V` (T2d); no tipo I, só queima o próprio capital.
- **Duplo recebimento entre moderadores:** o contrato não é comprometido na cadeia, e quem controla os dois lados pode levar a mesma evidência a dois árbitros. O log é o registro compartilhado de recibos (Signer de `M_i`, condição 9).
- **Injeção de prompt:** o chat livre chega ao Proposer de `M_i`, que é um LLM. A evidência que decide é tipada, o Signer não lê texto livre e o desvio de `R_τ` aparece em auditoria.
- **"Autônomo" não gameável:** a regra de origem (Estado 0) é verificada pelo Signer de cada lado.
- **Sem comitês escondidos:** sem beacon de consórcio (hash de bloco), sem cerimônia comum (provas transparentes ou CRS declarado), sem indexador privilegiado (a árvore de compromissos é reconstruível da cadeia).
- **Garantias autofinanciadas** (`R_M`, devolução de `F_intake` e de `f_i`, pagamento do tipo I) não têm execução on-chain: a credibilidade é o histórico público de reclamações honradas e recusadas.

## 7. Economia, objetivo de aprendizado e loop gain

### 7.1 Objetivo

`J = Σ_r (n_rec(r)/2) · w(c_r) · min(V_r, κ·c_r) · φ_r  +  γ · Σ_u w(c_u) · RET_u`

- `φ_r = 1` se a rodada é sucesso (Estado 0, item 3) e `0` em mediação, DPT ou sem confirmação (T4). Sem contestação, `φ` não tem valor intermediário.
- `w(c) = min(c/c_ref, 1)`, linear com teto: o peso é proporcional à queima até `c_ref`, e dividir uma queima em várias credenciais não aumenta o peso total (`Σ w ≤ queima total / c_ref`). Credencial com queima < `b_min` não conta. `w` nunca cresce com taxas cobradas por moderadores. Todas as constantes são do protocolo.
- `c_r`: custo irrecuperável externo da rodada (§6). Rodadas com txid: queima, taxa de mineração e a parte da taxa de trade da Bisq que não volta ao grupo do atacante. **Rodadas atômicas:** `c_r = Σ_s B_s / n_s(época)`, com `B_s` a queima da credencial do lado `s` e `n_s` o número de rodadas em que ela participou na época; cada unidade de queima é creditada uma só vez. Isso exige ligar rodadas (§12.11).
- `c_u`: queima da credencial do cliente `u`. `RET_u = 1` se `u` (nullifier por janela `W`) iniciou um novo pedido a M, a preço cheio, depois de uma rodada COOP (T7).
- "Excedente" não é observável no log; `min(V_r, κ·c_r)` é o proxy, truncado para que auto-negócio grande e barato não infle J.
- Ancoragem do proxy: comparar periodicamente J com uma amostra auditada. No ambiente, a amostra auditada vem do nível 2 e da verdade-base do simulador (§10.2). Se J sobe e a amostra não, o proxy descolou.
- J treina o papel de M (recrutar e parear). O papel de `M_i` tem recompensa própria (§8.4).

### 7.2 Risco de ruína

`C_M` e `R_M` são frações do capital de M. Por moderador, `Σ_abertas D ≤ A_agg,i ≤ min(θ·B_i, η·K_i)`: um bug de template ou um evento correlacionado dispara muitas disputas do mesmo moderador de uma vez. A falência de `M_i` encerra a oferta dele e vai ao log; a ordem de pagamento entre as vítimas é decisão aberta (§12.14).

### 7.3 Loop gain (medição empírica, não tabelada)

Ganho absoluto `a_n = J_{n+1} − J_n`; relativo `r_n = a_n/J_n`; `g_abs = a_{n+1}/a_n`; `g_rel = r_{n+1}/r_n`. A v2.3 dizia que `g_abs` persistentemente < 1 satura, e isso é falso: `a_n = 1/n` tem `g_abs < 1` em todo `n`, e J cresce como ln N, sem limite. Taxonomia corrigida:

| Regime | Critério | Exemplo | `J_N` |
| :-- | :-- | :-- | :-- |
| Satura | `limsup g_abs < 1` | `a_n = 0,5ⁿ` | converge (soma 2, com `a_0 = 1`) |
| Indeterminado | `g_abs → 1` por baixo, `a_n → 0` | `a_n = 1/n` ou `1/n²` | ≈ ln N, sem limite; ou converge para π²/6 |
| Linear | `a_n → c > 0` (`g_abs → 1`) | `a_n = 1` (guindaste: `g_rel = N/(N+1)`) | `N` |
| Polinomial | `a_n → ∞` com `g_abs → 1` (`g_abs > 1`, `g_rel < 1`) | `a_n = n` | ≈ `N²/2` |
| Exponencial | `g_rel = 1` (`g_abs` constante > 1) | `J_{n+1} = 2·J_n` | `2^N` |
| Superexponencial | `g_rel > 1` | `J_{n+1} = J_n²` | dupla exponencial |

- Medir com controle: o mesmo ciclo de Dream-RSI com o proponente de políticas congelado em v0 vs. evolutivo, sobre as mesmas sementes e os mesmos logs, com intervalo de confiança (§10.6). Com ruído, classificar o regime ajustando modelos a `a_n` (geométrico, potência, constante, exponencial), não por uma razão isolada. Hipótese nula: `limsup g_abs < 1` (o Dream-RSI melhora a heurística de busca, não o modelo; o feedback não fica mais forte).
- Referências a completar: o vídeo que usa o enquadramento (título, canal, data) e o paper financiado pela METR, separadamente. O 0,6 do vídeo é derivação própria da apresentadora a partir de uma estimativa autodeclarada (que, segundo o vídeo, a Anthropic reconhece superestimar), não um número oficial da METR.
- Teto prático: verificabilidade, a DPT (fallback que destrói valor) e Myerson–Satterthwaite.

## 8. Mercado de moderadores

### 8.1 Oferta do moderador

Cada moderador publica no log uma oferta assinada e renovável (T9):

| Campo | Conteúdo |
| :-- | :-- |
| `id_i` | O nó da Bisq registrado como mediador e agente de reembolso; o contrato nomeia os key rings dele. |
| Serviços | Recrutar e parear (papel de M), mediar e arbitrar (papel de `M_i`), ou os dois. |
| Classes | Conjunto de `τ` que aceita moderar e faixa `[V_min, V_max]`: é a origem da especialização. |
| `f_i(τ,V)` | Taxa por trade moderado (§2), com preço livre. |
| `A_i,τ`, `A_agg,i` | Cobertura declarada, por trade e agregada. |
| `B_i` | Lastro: BTC queimado (credencial de queima). É a única garantia que não depende de promessa. |
| `K_i` | Capital da carteira de reembolso, por prova de reservas assinada. Sem covenant, não se trava. |
| SLA | Prazos de resposta como mediador e como árbitro (Bisq: 24 h e 5 d). |
| Tipo | R (registrado na Bisq, elegível a reembolso da DAO) ou I (independente, auto-segurado). |
| Validade | Altura de bloco até a qual a oferta vale. |

A oferta é dado do log, não autoridade. Na Bisq 1 de produção só agentes registrados são atribuídos, então o tipo I só existe no fork (§12.2).

### 8.2 Seleção

O trade começa ⇔ valem as 6 condições (T10): (1) `M_i` aceita `τ` e `V`; (2) `D(V,d) ≤ A_eff,i` e `Σ_abertas D + D ≤ A_agg,i`; (3) A aceita `M_i`; (4) B aceita `M_i`; (5) taxa cobrada = taxa publicada; (6) `M_i` confirma até `T_accept` (silêncio vale recusa).

M propõe `M_i` no pareamento (no bypass, as próprias partes escolhem), e cada Signer aceita por política local (classes, cobertura, taxa máxima, tipo, histórico). Na Bisq 1 de hoje ninguém escolhe: a lista de mediadores aceitos de cada usuário é refeita com todos os registrados (`DisputeAgentManager`), a oferta leva essa lista, o maker sorteia o mediador entre os listados, e o agente de reembolso é sorteado entre todos os registrados. Para as condições 3 e 4 valerem, a oferta nomeia só `M_i` **\[API\]** e o agente de reembolso sai do mesmo nó **\[Fork\]** (§9.3). O moderador fica fixado no contrato antes do escrow; não há troca depois.

### 8.3 Cobertura e escala do 0,5 BTC

`A_eff,i = min(A_i,τ, θ·B_i, η·K_i, L_i,τ)` e `A_agg,i ≤ min(θ·B_i, η·K_i)`.

- Com `θ < 1`, a soma das obrigações abertas de `M_i` fica abaixo do que ele queimou. Quem entra planejando negar tudo e sumir ganha menos do que queimou, com margem `(1 − θ)·B_i` para as taxas recebidas. O lastro é custo afundado: depois da entrada, o que segura `M_i` é o valor futuro da franquia, e a contenção passa a ser `R_τ` pública e o log.
- `K_i` entra descontado por `η < 1` porque a prova de reservas não trava nada.
- `L_i,τ` faz a cobertura crescer com o histórico: novos entrantes começam pequenos.

Dois níveis precisam escalar (T11):

1. **Cobertura de cada moderador:** `A_eff,i`, que substitui o 0,5 BTC fixo do árbitro (wiki).
2. **Teto do valor do trade:** `TradeLimits.MAX_TRADE_AMOUNT` = 0,5 BTC no código. Com ele, uma cobertura de 10 BTC não vende nada além de `V` = 0,5 BTC. **Decisão:** no fork, `V_teto` configurável só em regtest **\[Fork\]**, e o limite por moderador fica com os Signers. Assim a Bisq não precisa ler o log da spec.

O valor máximo de um trade sob `M_i` é `V ≤ min(V_teto, MAX_TRADE_LIMIT, A_eff,i / (1 + d + comp(d)))`. A T11 tem exemplos com números ilustrativos.

### 8.4 Incentivos e recompensa do moderador

- `f_i` é adiantada e não depende do veredito (o mesmo princípio do `f_judge` da v2.3): `M_i` ganha `f_i` em qualquer desfecho.
- Pagar custa a `M_i` o valor `D` (tipo I) ou o adiantamento e o risco de câmbio do BSQ até o reembolso (tipo R). Daí o viés de negar (§6) e o de empurrar a mediação. Este último se contém sozinho: uma proposta ruim é recusada, e o mesmo agente arbitra pela fórmula.
- Provocação: um par sybil que força a arbitragem perde `(d − comp(d))·V` e faz `M_i` pagar `D`, uma razão de 13 % a 22 % (T2d). No tipo I, `f_i` precisa cobrir esse risco.
- **Recompensa no RL, por papel \[Aberto\]:** J (§7.1) nas rodadas em que o agente é M; lucro líquido nos trades em que é `M_i`: `Σ f_i` + reembolsos da DAO − pagamentos de veredito − custo do lastro e do capital parado, a preço-sombra. A falência é terminal. Se o mesmo agente exerce os dois papéis, a combinação (peso entre as recompensas ou políticas separadas) fica no §12.14.

### 8.5 Efeitos e modos de falha

O detalhe está na T12.

- **Especialização:** classes de disputa cara ficam sem moderador e só rodam na classe atômica.
- **Taxa maior:** mais cobertura e lastro custam capital, e `V` grande exige moderador de cobertura alta.
- **Seleção adversa:** `M_i` aceita só classes de baixa disputa, e a recusa até `T_accept` é privada. Contar recusas no log ou cobrar de quem recusa depois de aceitar fica no §12.14.
- **Fuga com o capital:** `K_i` é só prova, por isso entra com `η < 1` e o agregado fica abaixo de `θ·B_i`.
- **Falência:** obrigações abertas acima do saldo. A oferta sai e vai ao log; a ordem de pagamento está no §12.14.
- **Falhas correlacionadas:** `A_agg,i` limita a soma (§7.2).
- **Troca de moderador:** o moderador é fixado no contrato antes do escrow.
- **Sem recurso:** o veredito errado vale; a defesa é a escolha prévia, o log e a falência.
- **Liveness:** `M_i` silencioso deixa a vítima sem nada. A contenção é o SLA no log e o mercado, sem execução.

## 9. Integração com a Bisq

### 9.1 Mapeamento

| Spec | Bisq 1 |
| :-- | :-- |
| Classe com retenção | Trade da Bisq 1: depósito 2-de-2 e DPT |
| A (paga `V`, recebe o resultado) | Vendedor de BTC: trava `V + d·V` |
| B (entrega o resultado, recebe `V`) | Comprador de BTC: trava `d·V` e "paga" entregando o resultado (Estado 3R) |
| Entrega e liberação | `ConfirmPaymentStarted` (B); `ConfirmPaymentReceived` (A, depois que o Signer verifica `Val_τ`) |
| Meio de pagamento | **\[Aberto\]** (§12.3): um meio altcoin existente como portador, com endereço fictício e sem fork; ou um meio novo "resultado verificável" **\[Fork\]** |
| Pareamento | M pareia no Nostr; o maker cria a oferta (`CreateOffer`) e o taker a toma pelo id (`TakeOffer`) |
| Moderador `M_i` | Mediador e agente de reembolso nomeados no contrato |
| Fallback | DPT com trava `T_lock`: tudo aos Burning Men, e abre a arbitragem |
| Mediação | Proposta de `M_i` dentro da tabela de penalidades; final depois de enviada |
| Arbitragem e compensação | `M_i` paga `D(V,d)` da carteira de reembolso (regra da #411) |
| Reembolso | Tipo R: `Dao.CreateReimbursementProposal`, por voto; tipo I: nenhum |
| `c_r` | Taxa de mineração e a parte da taxa de trade que não volta ao grupo do atacante |

### 9.2 API gRPC

Já existe (T13): `Offers.CreateOffer`; `Trades.TakeOffer`, `ConfirmPaymentStarted`, `ConfirmPaymentReceived`, `CloseTrade` e `FailTrade`; `Wallets.GetNetwork` e `GetBalances`; `Dao.CreateReimbursementProposal`, `SetVote`, `PublishBlindVote`, `GetCycleInfo` e `GetVoteResults`; `DisputeAgents.RegisterDisputeAgent` (só regtest, com a chave de desenvolvedor). Nenhum RPC cobre disputa: a orquestração do mediador e do árbitro está nas janelas do desktop, com confirmações por pop-up.

A estender **\[API\]**, no desenho dos serviços atuais (proto → `GrpcDisputesService` → `CoreApi` → `CoreDisputesService`), só em regtest e com o Signer fora do RPC:

| RPC | Papel | Faz |
| :-- | :-- | :-- |
| `Disputes.GetDisputes`, `GetDispute` | todos | Lê tickets, estado e resultado. Já tem protótipo (só leitura, só regtest). |
| `Disputes.OpenDispute` | trader | Abre mediação; no tipo REFUND, assina a reclamação e publica a DPT. |
| `Disputes.SendMediationResult` | mediador | Envia a proposta de payout, final depois de enviada. |
| `Disputes.AcceptMediationResult` | trader | Aceita a proposta. |
| `Disputes.ValidateRefundClaim` | árbitro | Valida a reclamação e a cadeia de txs e devolve o resultado da validação. |
| `Disputes.PayoutRefund` | árbitro | Paga e fecha o ticket; os pop-ups viram parâmetros explícitos (aprovação do operador, taxa de mineração, valores). |
| `DisputeAgents.GetDisputeAgents` | todos | Lista os agentes registrados. |
| `Offers.CreateOffer` com `accepted_mediators` | maker | Nomeia `M_i` como único mediador aceito da oferta. |

### 9.3 Mudanças no fork de teste \[Fork\]

1. O agente de reembolso passa a ser o registrado no mesmo nó do mediador escolhido, no lugar do sorteio (`OpenOfferManager`). Sem ele, a oferta não fica disponível.
2. O taker deixa de sortear um mediador quando a resposta do maker vem sem ele (`ProcessOfferAvailabilityResponse`): falha fechada.
3. `V_teto` configurável só em regtest (`TradeLimits.MAX_TRADE_AMOUNT`).
4. Opcionais: o meio de pagamento novo (§12.3) e o hash do contrato comprometido no depósito, para o registro de recibos não depender do log (§12.14).

Para valer em produção, cada mudança precisa de proposta aceita pela Bisq. A guarda contra mainnet e a conferência de evidência ficam no ambiente e no Signer, não no fork. Não verifiquei se a Bisq aceita o mesmo nó como mediador e agente de reembolso de um trade.

## 10. Ambiente de RL

### 10.1 Formulação

- **Agentes em treino:** os moderadores, cada um com o próprio Proposer e recompensa por papel (§8.4).
- **Traders:** roteirizados por perfil (honesto, atrasado, que não responde, que cancela, fraudador que não entrega ou não libera, provocador), com frequências que são parâmetro do ambiente. Traders aprendidos ficam para depois.
- **Passo:** um turno. O bloco tem `t_b` turnos, e só o ambiente minera (§10.3).
- **Observação:** o log público (ofertas, commits, estatísticas, recibos), o estado próprio (saldos, rodadas e casos abertos), as mensagens tipadas recebidas e, para `M_i`, o chat e a evidência revelada das próprias disputas. Nunca o estado privado dos outros, a verdade-base ou o Signer.
- **Ação:** mensagens tipadas ao próprio Signer, que aplica a máscara de ações legais (T6, T2e). Como M: aceitar ou rejeitar pedido, propor, parear, sugerir `M_i`. Como `M_i`: publicar, renovar ou retirar oferta; aceitar ou recusar caso; propor mediação; dar veredito; pedir reembolso; mover capital da carteira de reembolso; queimar lastro.
- **Dinâmica:** nível 1 (as tabelas) ou nível 2 (Bisq em regtest via gRPC).
- **Recompensa:** atribuída quando fica observável: φ na liquidação, RET depois de `W`, reembolso depois do ciclo da DAO.
- **Episódio:** `H` blocos, com população, orçamento de moeda de teste e preços-sombra iniciais. A falência de `M_i` o tira do mercado.

### 10.2 Dois níveis

| Nível | O que é | Para quê |
| :-- | :-- | :-- |
| 1: simulador | As tabelas T1–T12 em código, com semente e relógio por bloco | Treino: episódios rápidos; mede φ, J, RET e o ganho de laço |
| 2: Bisq em regtest | bitcoind regtest, seednode, moderadores e traders como daemons da Bisq, tudo pela API (§9.2) | Auditoria: confere o nível 1 (a amostra auditada do §7.1) e mostra o que o simulador não vê; é lento |

Os moderadores do nível 2 são daemons, não instâncias desktop como o mediador e o árbitro do "localnet" da Bisq.

### 10.3 Redes e relógio

| Rede | Trava da DPT | Ciclo da DAO | Uso |
| :-- | :-- | :-- | :-- |
| Regtest | 5 blocos | 13 blocos | Treino e auditoria; a única em que o fluxo do árbitro fecha sem provedor de mempool |
| Testnet | 1.440 / 2.880 blocos | 1.012 blocos | Avaliação ocasional: lenta e sem reset |
| Mainnet (referência) | 1.440 / 2.880 blocos | 4.680 blocos | Nunca |

Em regtest a trava e o ciclo mantêm aproximadamente as proporções da mainnet: 1 bloco ≈ 2 a 2,5 dias. Os SLAs da Bisq (24 h, 48 h, 5 d) não estão no código e viram turnos. Com `t_b = 8` turnos de cerca de 6 h, o mediador responde em 4 turnos, as partes em 8 e o árbitro em 20; a mediação cabe nos 40 turnos da trava. `t_b` é parâmetro do ambiente (§12.15).

### 10.4 O que quebra com moeda de teste

| Ponto | Correção no ambiente |
| :-- | :-- |
| Custo irrecuperável grátis (sybil e auto-negócio inflam J) | Orçamento de moeda de teste por agente e geração; queima e taxas debitadas a preço-sombra; `κ`, `w`, `θ` e `η` calibrados nesse preço |
| Entrada de moderador sem bond (chave de desenvolvedor) | Custo de entrada = lastro `B_i` a preço-sombra; as chaves de desenvolvedor ficam com o ambiente |
| BSQ sem mercado | Preço do BSQ modelado pelo ambiente |
| DAO feita de pessoas | Oráculo com probabilidades de aprovar e de detectar caso falso; em alta fidelidade, DAO real em regtest com eleitores roteirizados (`SetVote`, `PublishBlindVote`) |
| Evidência não conferida em regtest | O ambiente confere depósito e DPT no bitcoind local antes de o Signer de `M_i` assinar |
| Teto de 0,5 BTC | `V_teto` configurável em regtest (§9.3) |
| Recibo duplicado entre moderadores | Registro de recibos no log, consultado pelo Signer |
| Aleatoriedade e sorteios | Só o ambiente minera e semeia |
| Reprodutibilidade (o cliente da Bisq provavelmente não é determinístico; não verificado) | Mesma semente, mesmas ações, mesma altura de bloco; o nível 1 é a referência |

### 10.5 Isolamento e guarda contra mainnet

- Cada agente só altera o próprio Proposer. Ficam fora do alcance: Signer, J e φ, seleção e cobertura, `R_τ`, minerador, faucet, oráculo da DAO, registro de recibos, amostra auditada, avaliador e chaves de desenvolvedor.
- O Signer recusa rede e endereço que não sejam de regtest ou testnet (`bcrt1`, `tb1`). Os daemons rodam com `--baseCurrencyNetwork=BTC_REGTEST` fixo. Nenhuma carteira tem saldo real, e a rede de saída do ambiente só alcança os nós locais.
- A API estendida recusa mainnet, como o `RegisterDisputeAgent` já faz.

### 10.6 Ciclo de RSI

1. Na geração `n`, cada agente em treino tem o Proposer `v_n` (prompt, heurísticas, parâmetros e código do Proposer).
2. O próprio agente, ou o ciclo Dream-RSI, propõe `v_{n+1}`.
3. `v_{n+1}` roda em sementes de validação no nível 1 e é aceito se melhora a recompensa com intervalo de confiança e se a amostra auditada (nível 2) não piora. A segunda condição barra o Goodhart contra o proxy.
4. A avaliação fora da política usa as propensões do log (Estado 0A, item 3).
5. Controle: Proposer congelado em `v0`, mesmas sementes. O ganho de laço é medido sobre `J_n` (§7.3).

## 11. Ordem de implementação

1. Signer determinístico isolado (antes de qualquer centauro), com a guarda de rede.
2. Nível 1 do ambiente: simulador das tabelas T1–T12, com semente, relógio por bloco, mercado de moderadores e instrumentação de J, RET, `c_r` e do controle de `g` desde o início.
3. MVP atômico: uma classe `τ` com verificador barato em circuito (problema de otimização com checador), ZKCP por HTLC, M só no matching, origens proativa e pedido, `F_intake` com devolução, logs públicos.
4. API gRPC de disputa **\[API\]**: a leitura já tem protótipo; depois `OpenDispute`, `SendMediationResult`, `AcceptMediationResult`, `ValidateRefundClaim`, `PayoutRefund`, `GetDisputeAgents` e `CreateOffer` com mediadores aceitos.
5. Fork mínimo **\[Fork\]** (§9.3).
6. Nível 2: regtest com moderadores daemon e um trade com retenção, ponta a ponta, em cada caminho (cooperativo, mediado, arbitragem com e sem reembolso da DAO).
7. Credenciais ZK com nullifier, árvore de compromissos e RET.

## 12. Decisões em aberto

1. **Classe com caução:** sair da spec (proposta) ou voltar com fallback próprio, o que recria a DPT e daria a `κ` um segundo papel (aí, outro símbolo para a margem de dissuasão).
2. **Profundidade da integração:** I-1, cliente da Bisq 1 pela API estendida (proposta: é a única com ambiente de teste local com DAO); I-2, protocolo dentro da Bisq 2; I-3, só reputação. Para produção: quem registra os moderadores e se o tipo I é aceito.
3. **Meio de pagamento da retenção:** portador altcoin existente (sem fork; proposta para o nível 2) ou meio novo "resultado verificável" (fork, com trava e limites próprios).
4. Prêmio quando M pareia dois pedidos ou ofertas já abertos: proposta 0 (só `F_intake`). Confirmar.
5. Modo pedido: quem paga `p` (só o recrutado, ou divisão entre os dois com teto total `p`).
6. **"Pedido ou oferta compatível"** (revisão, item 6): publicar oferta ampla é grátis, e todo cliente racional deixaria de contar como recrutado. Proposta: a oferta só conta com credencial de queima proporcional a `V`, faixa de `V` estreita, idade mínima e no máximo uma ativa por nullifier.
7. `F_intake` por revelação (ZKCP de introdução) como alternativa executável à devolução reputacional.
8. Provas transparentes vs. CRS declarado; custo de prova da primeira classe.
9. **Integridade do log** (revisão, item 2): relays não dão ordem, anti-omissão nem versão única. Proposta sem comitê: raiz Merkle por época ancorada em OP\_RETURN, recibos contra-assinados por A e B, e o Signer só conta entradas com ≥ k confirmações. Rodadas fora do log, com clientes sem Signer, escapam dos tetos (risco residual).
10. **Griefing da recusa proativa** (revisão, item 3): a recusa assinada queima `C_M` sem custo para quem recusa. Proposta: só queima se vier com credencial de queima ≥ `ε·C_M` (nullifier por janela), o que limita o fator de griefing a `1/ε`.
11. **Credenciais × contagem de rodadas** (revisão, item 5): `c_r = Σ B_s/n_s` exige ligar rodadas. Proposta: nota com saldo de crédito `R`; a rodada revela `c_r ≤ R` e reemite a nota com `R − c_r` e nullifier novo.
12. **Regra de veredito `R_τ`:** só auditada (proposta: `M_i` decide, e o papel de árbitro é treinável) ou forçada pelo Signer de `M_i` (elimina o viés de negar e a injeção de prompt, mas tira a decisão do agente).
13. **Payout mediado:** φ = 0 e sem recibo de RET (proposta). Confirmar.
14. **Mercado:** tipos (proposta: híbrido R e I); quem paga `f_i` (proposta: metade cada lado); cobrança de recusa tardia; ordem de pagamento na falência (primeiro a chegar ou proporcional); registro de recibos (proposta: log primeiro; o hash do contrato no depósito é mudança de protocolo); recompensa do moderador por papel e como combiná-las.
15. **Calibração** no ambiente: `κ`, `γ`, `c_ref`, `b_min`, `θ`, `η`, `W`, `P` (limitado pelo bypass), `L_i,τ`, `T_accept`, `T_match`, `T_prop`, `T_round`, preços-sombra, `t_b` e perfis de traders.
16. Referências do §7.3: o vídeo e o paper financiado pela METR.

## Fontes da Bisq

A lista completa está na seção Fontes de [`tabela-verdade-sem-contestacao.md`](tabela-verdade-sem-contestacao.md). As principais:

- [grpc_services.proto](https://github.com/bisq-network/bisq/blob/master/proto-grpc/src/main/proto/grpc_services.proto): serviços e RPCs da API.
- [refund-direct-payout.md](https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/refund-direct-payout.md), [contract-dispute-agents.md](https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/contract-dispute-agents.md), [mediation-payout-finality.md](https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/mediation-payout-finality.md) e [refund-claimant-authentication.md](https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/refund-claimant-authentication.md): pagamento do árbitro, agentes no contrato, finalidade da mediação e autenticação da reclamação.
- [trade-limits.md](https://github.com/bisq-network/bisq/blob/master/docs/trade-limits.md): teto de 0,5 BTC no código.
- [DisputeAgentSelection.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/availability/DisputeAgentSelection.java) e [DisputeAgentManager.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/support/dispute/agent/DisputeAgentManager.java): sorteio e auto-aceite dos agentes.
- [MakerSetsLockTime.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/trade/protocol/bisq_v1/tasks/maker/MakerSetsLockTime.java) e [Param.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/dao/governance/param/Param.java): trava da DPT e fases da DAO por rede.
- [Proposta #411](https://github.com/bisq-network/proposals/issues/411): compensação da vítima.
- [Tabela de penalidades](https://bisq.wiki/table-of-penalties/), [mediador](https://bisq.wiki/mediator/) e [árbitro](https://bisq.wiki/arbitrator/) (wiki).
