# Especificação Técnica v2.7: Câmara de Compensação Cega sobre Bitcoin/Lightning, integrada à Bisq

*Versão 2.7 · as decisões econômicas são do modelo que modera, e sem dinheiro ele para · escassez realista, só em BTC, sem BSQ · tarefas como tokens não fungíveis num livro P2P direto · o moderador ganha por cooperação bem-sucedida entre outros agentes · destino: ambiente de RL para Recursive Self-Improvement, só em rede de teste*

Marcadores: **\[Núcleo\]** implementável com primitivas existentes; **\[Preliminar\]** exige protótipo e revisão criptográfica; **\[Aberto\]** decisão pendente (§12); **\[API\]** estende a API gRPC da Bisq sem mudar o protocolo de trade; **\[Fork\]** muda uma regra da Bisq no fork de teste e, para valer em produção, precisa de proposta aceita pela Bisq.

Tabelas-verdade (enumeração de cada ponto de decisão, contas e fontes): [`tabela-verdade-sem-contestacao.md`](tabela-verdade-sem-contestacao.md), citadas aqui como T0–T17; a T14 é o jogo (§7.1), a T15, o livro de tarefas (§3.1), a T16, o que o modelo decide e quando ele para (§8.4 e §7.2), e a T17, a escassez do ambiente (§10.7). Os fatos da Bisq vêm do código e das specs do repositório bisq-network/bisq (commit c277a8a, 11/12/2026), salvo os marcados (wiki). A v2.6 continua em [`especificacao-v2.6.md`](especificacao-v2.6.md).

## 0. Mudanças em relação à v2.6

- **As decisões econômicas são do modelo.** Que valores e casos o moderador aceita, com lucro ou sem, a que preço, com que `λ` na banda, quem ele recruta: tudo isso é escolha dele. Aceitar prejuízo para ganhar reputação é legítimo, e nenhuma regra de lucro o impede. O ambiente decide só o que protege as partes ou terceiros, o que mede a verdade e os termos já fixados no OPEN (§8.4, T16).
- **Sem dinheiro, ele para, porque falhou.** O moderador que não paga o que deve, ou que não cobre nem o menor trade do mercado, sai do mercado e encerra o episódio com o `G_i` que já tinha (§7.2, T16).
- **Só BTC, sem BSQ.** Todo moderador é auto-segurado (tipo I): paga `D(V,d)` do próprio bolso, em BTC, e ninguém repõe. A vítima recebe o mesmo que na Bisq. O tipo R, que a DAO da Bisq reembolsa em BSQ, sai do caminho padrão: fica como opção de quem se registrar na Bisq e, no ambiente, como controle (§8.1, §10.7).
- **Escassez realista.** O moderador entra com uma carteira só, e dela saem o lastro, os vereditos, a mineração e o custo de ficar no ar. As carteiras de entrada são sorteadas, com 80 % dos BTC em 20 % dos moderadores, porque quem começa com muito tem pouco motivo para trabalhar. A demanda é disputada com rivais e nenhum satoshi nasce do nada. Cada número do ambiente tem fonte ou está marcado como suposição (§10.7, T17).
- **O lastro é escolha do modelo:** quanto queimar e quando (§8.3).
- **`V_min` deixa de ter regra de lucro.** A v2.6 pedia `V_min` acima do custo on-chain. Agora a faixa é livre, e o protocolo só tem o piso técnico da Bisq, `V_piso` = 0,003 BTC (§2).
- **`λ` e a divisão de `f_i` saem da classe e vão para a oferta.** Cada `M_i` publica o seu `λ`, quanto de `f_i` cabe a A e a B e, se quiser, uma taxa por faixa de valor. O trade fica com os termos do OPEN: mudar ou retirar a oferta não o altera (§8.1, Estado 1).
- **Teto do `λ` confirmado no código.** A janela do mediador da Bisq já deixa ao penalizado pelo menos 5 % de `V`; o RPC que a substitui mantém o limite, e a banda é `comp(d) ≤ λ ≤ d − 5 %` (Estado 4, §9.2).
- **O Signer confere só a forma da oferta**, nunca o preço nem o lucro (§3).
- **Observação do moderador.** Para decidir, o modelo vê a própria conta, o log, as ofertas e estatísticas dos rivais e o livro (§10.1).
- **Aceitação de uma política nova.** Não há regra de lucro nem de capital. Reprova quem fica sem dinheiro mais vezes que a política atual, ou deixa mais vítimas sem pagamento que ela (§10.6).
- **Símbolos novos:** `V_piso`, `K_min`, `K_0` e `c_op`.

## 1. Escopo, modelo de confiança e invariantes

Câmara de compensação para **negociações de valor por tarefa verificável** entre humanos, "centauros" (humano+IA) e agentes autônomos, com moderadores em mercado livre. Cada tarefa é não fungível: um token com contexto, prazo e resultado únicos, negociado num livro P2P direto (§3.1). **Não** se destina à mediação de conflitos confidenciais subjetivos. Nesta versão o produto é um **ambiente de RL**: as regras abaixo são a dinâmica e a recompensa (§10).

- **Objetivo (o mais importante).** O ganho máximo do moderador é fazer o máximo de cooperações bem-sucedidas entre outros agentes. Cooperação é uma negociação na Bisq de um valor `V` em troca de uma tarefa, no formato do dilema do prisioneiro (§7.1). O moderador ganha quando os dois lados cooperam; mediação, arbitragem e dinheiro são meios, não fins.
- **Autonomia econômica.** Toda escolha econômica do moderador é do modelo que o opera (§8.4, T16). Ele pode trabalhar sem lucro, ou com prejuízo, para ganhar a confiança de quem o escolhe. O limite é o dinheiro: quem fica sem ele falhou e para (§7.2).
- **Papéis.** `A` é o dono da tarefa: lista o token, paga `V` e recebe o resultado (é "o pagador"); `B` toma o token, executa a tarefa e recebe `V`. Moderadores oferecem dois serviços: recrutar e parear (o papel de M na v2.3), e mediar e arbitrar trades da Bisq. Numa rodada, `M` é o moderador que a recrutou ou pareou, e `M_i` é o moderador que o contrato do trade nomeia como mediador e árbitro. Podem ser o mesmo agente (§6).
- **Custódia.** Zero-TTP vale para o escrow vivo: o depósito 2-de-2 da Bisq é só de A e B, e nenhum moderador tem chave dele. **Não vale zero-TTP na compensação:** depois da DPT o escrow inteiro já foi aos Burning Men da Bisq, e a vítima depende de `M_i` pagar do bolso, dentro da cobertura `A_eff,i` (§8.3).
- **Julgamento.** `M_i` media (só propõe; as partes assinam) e arbitra (decide quem vence; o valor é fórmula). As duas coisas se ancoram na regra pública `R_τ` (Estado 5), e o juízo se reduz a quem desertou. Veredito errado, assinado uma vez, não é punível on-chain; a contenção é a escolha prévia, o log, o mercado e o próprio objetivo: um moderador sem credibilidade perde cooperação (§7.1).
- **Sem autoridade própria.** A spec não cria comitê, DAO, federação, pool, painel de juízes, consórcio de aleatoriedade nem cerimônia de setup. A DAO da Bisq fica fora do laço: só entra para o moderador que escolher o tipo R (§8.1).
- **Só BTC.** Trade, depósitos, taxas, lastro, compensação e custos são em BTC. Ninguém precisa de BSQ: as taxas de negociação da Bisq também se pagam em BTC.
- **Bypass livre.** A e B podem negociar direto no livro, sem M, e escolher só o `M_i` no mercado (§8.2); taxas e bônus de M são zero. Fora da spec (outro mediador, HTLC) não há crédito para ninguém. M compete por valor, não por exclusividade.
- **Piso de proteção humana para todos.** Signer determinístico, consentimento acima do limiar e proteção contra coerção. A declaração voluntária "sou agente" é só metadado do log, sem efeito no Signer.
- **Logs públicos em commit-reveal com sal:** metadados verificáveis e `H(sal ‖ transcrição)`; o conteúdo é revelado só em disputa (a `M_i`) ou auditoria.
- **Só rede de teste.** Regtest para treino e auditoria, testnet para avaliação. O Signer recusa mainnet, e nenhum agente tem chave com saldo real (§10.5).
- **Acesso à Bisq só por gRPC**, com a API estendida onde faltar (§9.2). Nenhuma automação de UI.
- **Premissas (dez/2026):** nenhum covenant ativo no Bitcoin; Bisq 1 (2-de-2 clássico com DPT) no commit lido; relays Nostr independentes.

## 2. Parâmetros, fórmulas e limites

Classes: **com retenção**, a única ativa: um trade da Bisq, com `V` retido no depósito 2-de-2 junto dos depósitos de segurança, tranche única e disputa da Bisq. **Atômica** (ZKCP/HTLC) e **com caução**: suspensas **\[Aberto\]** (§12.1).

| Parâmetro | Símbolo | Regra |
| :-- | :-- | :-- |
| Classe | `τ`, `Val_τ`, `R_τ`, `λ` | Endereçada por conteúdo (hash do validador); qualquer um publica. Publica também a regra de veredito `R_τ` e o `λ` padrão da mediação. |
| Teto por classe | `V_max,τ` | Calculado do log público: cresce com rodadas e volume lastreados em custo irrecuperável e com o tempo; cai com a taxa de mediação e de DPT do hash. Ninguém o concede. |
| Valor | `V` | Preço do token combinado no livro (§3.1): `V = p·S_j`, com `p` na banda e na grade. `V_piso ≤ V ≤ V_max,τ`. A faixa que cada moderador aceita, `[V_min, V_max]`, é escolha dele, sem regra de lucro (§8.4). Tranche única. |
| Piso técnico | `V_piso` | 0,003 BTC: o menor `V` em que as porcentagens da spec são as da Bisq. Abaixo dele valem mínimos fixos dela (0,0003 BTC de depósito de segurança e 0,00015 BTC para o penalizado na mediação), e `d·V`, `λ·V` e `D(V,d)` deixam de valer. É limite de protocolo, não de lucro (T16). |
| Tarefa (token) | `j`, `S_j`, `D_j`, `u_A`, `c_{B,j}` | Cada tarefa é um token único `j` (§3.1). Públicos: `S_j`, o valor de referência, e `D_j`, o prazo: o bloco até cujo fim o resultado tem de estar entregue. Privados: `u_A`, o valor do resultado para o dono A, e `c_{B,j}`, o custo de cada B nesse token. No ambiente, sorteados por token e por par (B, token) (§10.1). Há dilema no trade ⇔ `c_{B,j} < V < u_A` (§7.1); onde não há ambiguidade, `c_B` é o custo do B do trade. |
| Banda e grade | `s`, `Δp` | Preços do livro: `p ∈ [1 − s, 1 + s]`, em passos de `Δp`. No ambiente, `s` = 10 % e `Δp` = 1 % de `S_j` **\[Aberto\]** (§12.20). |
| Último bloco do livro | `h_max(D_j)` | `h_max(D) = ⌊((D + 1)·t_b − 1 − T_round)/t_b⌋ − Δ_conf`, com `T_round` em turnos e `Δ_conf` em blocos: o último bloco em que um trade aberto ainda confirma o depósito e cumpre `T_round` até o fim do bloco `D`. Com `t_b` = 8, `T_round` = 12 turnos e `Δ_conf` = 1 bloco, `h_max(D) = D − 2` (T15). |
| Teto de V no código | `V_teto` | Bisq: `TradeLimits.MAX_TRADE_AMOUNT` = 0,5 BTC, que limita o parâmetro da DAO `MAX_TRADE_LIMIT` (0,25 BTC na mainnet, o valor do mundo escasso, §10.7). No fork, configurável só em regtest **\[Fork\]**. |
| Depósito de segurança | `d` | Fração de `V` que A e B travam no depósito (a Bisq aceita 15–50 %; o taker iguala o maker). Na spec, `17,5 % ≤ d ≤ 50 %`: abaixo não há linha na tabela de compensação. |
| Compensação | `comp(d)` | Degrau da #411 (T2b): 17,5 → 1,5; 20 → 3; 25 → 4; 30 → 6; 35 → 8; 40 → 10; 45 → 12; 50 → 14 (% de `V`; vale a linha mais alta ≤ `d`). |
| Valor devido | `D(V,d)` | `D(V,d) = V·(1 + d + comp(d))`: o que `M_i` paga ao vencedor depois da DPT. No jogo (§7.1, T14) aparece sempre com os argumentos, para não confundir com a estratégia D (desertar). |
| Penalidade da mediação | `λ` | Fração de `V` que o desertor perde para o vencedor na mediação (Estado 4). `M_i` o escolhe na oferta, com `comp(d) ≤ λ ≤ d − 5 %` (sem escolha, vale o padrão da classe), e ele fica fixo no OPEN: publicado antes do trade, não serve de alavanca no caso (§8.4). |
| Credibilidade | `σ` | Probabilidade de `M_i` pagar `D(V,d)` quando `R_τ` manda. Não é parâmetro: os traders a estimam do log (pagamentos, negativas, inadimplências). `(C, C)` resiste a quem recusa a mediação ⇔ `σ·D(V,d) > c_B` (§7.1). |
| Taxa de moderação | `f_i(τ,V)` | Publicada na oferta de `M_i`; por trade moderado; paga no FUNDED (B antes de tomar; A ao ver o trade, antes de o depósito confirmar, §12.24) e devolvida só se o depósito não confirmar até `T_match`; igual com ou sem disputa e em qualquer veredito. `M_i` escolhe o valor, que pode ser zero ou mudar por faixa de `V`, e quanto cabe a A e a B. Nunca entra em `c_r` nem em `G_i`. |
| Cobertura | `A_i,τ`, `A_agg,i`, `A_eff,i` | `A_eff,i = min(A_i,τ, θ·B_i, η·K_i, L_i,τ)` por trade e `A_agg,i ≤ min(θ·B_i, η·K_i)` no agregado (§8.3). |
| Lastro, capital, histórico | `B_i`, `K_i`, `L_i,τ` | `B_i`: BTC queimado por `M_i`, verificável on-chain; sai da própria carteira, quando e quanto ele quiser. `K_i`: a carteira dele, uma só, por prova de reservas assinada (não vinculante): recebe taxas e bônus e paga vereditos, lastro, `C_M`, mineração e `c_op`. `L_i,τ`: limite que o log dá ao histórico de `M_i` em `τ`, calculado como `V_max,τ`. |
| Capital mínimo | `K_min` | O que cobre o menor trade do mercado: `K_min = D(V_inf, d)/η`, com `V_inf = max(V_piso, (1 − s)·min S_j)`. Abaixo dele, sem trade aberto, o moderador falhou (§7.2). No mundo escasso, 0,01107 BTC (T16). |
| Carteira de entrada e custo de operar | `K_0`, `c_op` | `K_0`: tudo o que o moderador traz ao entrar; nada mais entra de fora no episódio. É sorteado, e a maioria entra com pouco. `c_op`: o que ficar no ar custa por bloco (nó e inferência), com trade ou sem. No mundo escasso, `K_0` tem média de 0,33 BTC, e `c_op` é de 6.000 sats (§10.7, T17). |
| Caução proativa | `C_M` | Por destinatário, limitada a fração do capital de M; queimada em recusa assinada (Estado 0B). |
| Garantia de M | `R_M` | Só a devolução de `F_intake`: autofinanciada, sem execução on-chain; vale o log de reclamações honradas e recusadas. |
| Taxa de ingresso | `F_intake` | Paga uma vez, no ingresso de um pedido (Estado 0A); devolvida em REJECT, em silêncio até `T_accept` ou sem pareamento até `T_match`. |
| Bônus | `P`, `p = P/2` | Bônus voluntário a M, pago depois do payout cooperativo, com teto por origem (Estado 0) conferido pelo Signer de quem paga. Vira capital; não entra em `G_i`. |
| Ganho e objetivo | `G_i`, `J`, `φ`, `w`, `c_r` | Definidos no §7.1. |
| Prazos | `T_round`, `T_rel`, `T_accept`, `T_match`, `T_prop`, `T_lock`, `Δ_conf`, `W` | `T_round(τ,V)`: prazo de entrega de B, por classe e valor, nunca por perfil. `T_rel`: prazo de A para liberar depois da entrega. `T_accept`: prazo de resposta de quem recebe um pedido (M no INTAKE, `M_i` na seleção); silêncio vale recusa. `T_lock`: trava da DPT (Bisq: 1.440 blocos altcoin, 2.880 fiat; regtest: 5). `T_round < T_rel`, e a mediação cabe antes de `T_lock − Δ_conf`. `W`: janela do RET (§5.3). O prazo `D_j` do token fecha o livro em `h_max(D_j)` e não muda `T_round` (§12.21). |
| Constantes | `κ`, `c_ref`, `b_min`, `θ`, `η` | Do protocolo, nunca de um moderador. `κ`: razão máxima entre crédito e custo irrecuperável, nas credenciais e no RET. `c_ref`: custo que satura `w` (regula contagem × valor, §7.1). `b_min`: queima mínima por credencial. `θ ∈ (0,1)`: cobertura agregada por unidade de lastro queimado. `η ∈ (0,1)`: desconto da prova de reservas. |

## 3. Chaves, Signer determinístico, credenciais e aleatoriedade

- **Proposer vs. Signer (antes de qualquer centauro).** O LLM só propõe, sobre mensagens tipadas por classe `τ`. Texto livre só existe no chat de disputa da Bisq e é dado: chega ao Proposer de `M_i`, nunca ao Signer. A assinatura é de um Signer isolado, que nunca decide a partir de texto livre. Num trade da Bisq quem assina as transações é o daemon da Bisq; o Signer é o único processo com a senha da API do daemon e autoriza cada chamada gRPC (§9.2). O Proposer nunca fala com o daemon.
- **Signer dos clientes (T6).** Valida: rede de teste; o contrato da Bisq (agentes = `M_i`, `V`, `d`); tetos de exposição por rodada e agregado; confirmação humana acima do limiar; provas ZK de forma determinística; regra de origem e teto do bônus (Estado 0); seleção do moderador (§8.2), com os limites de `M_i` lidos do log; `17,5 % ≤ d ≤ 50 %`; `V_piso ≤ V ≤ V_teto`; a política local de classes e de moderadores aceitos. **Liberação (A):** só com `Val_τ(r) = 1`, e nunca sozinho: a decisão é de A, senão não há dilema. **Mediação:** só assina aceite de proposta dentro da banda publicada no OPEN (vencedor por `R_τ`, com o `λ` da oferta de `M_i`); dentro dela, decide o trader. **Livro (T15):** só lista, toma ou contrapropõe com preço na banda e na grade, até `h_max(D_j)` e com saldo livre para o depósito; toma pelo hash da oferta, que fixa token, preço e os `M_i` aceitos.
- **Signer de `M_i` ao pagar um veredito (T2e).** Autoriza o pagamento só se valem as 11 condições: rede de teste; DPT confirmada e trava vencida, conferidas no bitcoind local (a Bisq não confere em regtest); commit e revelação da transcrição batem; veredito no cardápio, com o motivo em hash; destinatário = endereço do vencedor no contrato; valor `= D(V,d)`, com a soma ≤ pote do contrato e ≤ capacidade do output do depósito; valor pago ≤ `A_eff,i` (o excedente, se a cobertura caiu depois do início, segue o Estado 5, item 5); `Σ_abertas D ≤ A_agg,i`; confirmação humana do operador acima do limiar; recibo único (nem o depósito nem a DPT já pagos, no registro local da Bisq e no log); reclamante autenticado (`bisq-refund-claim-v1`). A reserva do recibo é gravada antes de transmitir (falha fechada, como na Bisq). O Signer confere o veredito contra o cardápio, não contra `R_τ` (§12.12). Ao propor mediação, confere só a forma da proposta: um vencedor, que recebe `V + d·V + λ·V`, com o `λ` publicado no OPEN.
- **Signer de `M_i` ao publicar a oferta (T16).** Confere só a forma: autor, classe e serviço existentes, valores inteiros e não negativos, `λ` na banda e taxas entre 0 e 100 %. Não julga preço, faixa de `V` nem lucro. Taxa negativa é recusada: pagar para alguém entrar num trade é comprar cooperação, não moderar. Uma oferta recusada deixa o moderador fora do mercado naquele bloco.
- **Signer de `M_i` ao queimar lastro.** Quanto queimar é escolha dele. O Signer só recusa queimar o que ele deve: a queima e a taxa da transação cabem em `K_i − Σ_abertas D`.
- **Transporte.** O resultado cifrado só circula de B para A, nunca via M: a entrega é uma publicação cifrada para A (Estado 3), aberta a `M_i` só em disputa.
- **Chaves.** `pk_disc` (opt-in, perfil linkável, isolado do saldo) recebe propostas PROACTIVE; `pk_A`, `pk_B` são efêmeras por rodada, e as chaves de trade da Bisq, efêmeras por trade. Logo os traders não têm reputação entre rodadas além das credenciais, e a cooperação depende do moderador, não de jogo repetido entre eles. Cada moderador tem identidade pública persistente no log. Como `M_i`, ele tem `id_i` (o nó registrado na Bisq como mediador e agente de reembolso, cujos key rings o contrato nomeia) e a chave da carteira. Não há chave de atestação.
- **Credenciais ZK sem emissor.** Prova de queima on-chain com nullifier, usada na reputação portável e no RET. O teto `V ≤ κ·custo` vale por credencial: o nullifier trava a capacidade enquanto a rodada está aberta e a renova depois sem ligar rodadas (estilo e-cash). **\[Preliminar\]** Queimar para um OP\_RETURN com compromisso `cm = H(segredo)` e provar pertencimento a uma árvore de compromissos por faixa de valor, reconstruível da cadeia. Contar o uso da credencial por rodada contradiz o "sem ligar rodadas" (§12.11).
- **Provas e aleatoriedade sem comitê.** Preferir provas transparentes (família STARK); um SNARK com CRS exige declarar o CRS como ponto de confiança. Aleatoriedade: hash de um bloco futuro, sem beacons de consórcio. No ambiente, só o ambiente minera (§10.5).
- **Livros.** O livro de tarefas (§3.1): listagens e contrapropostas em relays Nostr compartilhados, cada listagem apontando a oferta indivisível da Bisq. Pedidos a M e propostas de M também no Nostr; ofertas de moderadores no log (§8.1). Reputação portável por credenciais.
- **Log.** No ambiente o log é mantido pelo ambiente (nível 1) ou ancorado na regtest (nível 2). Fora dele, a integridade do log (ordem, anti-omissão, uma só versão) é decisão aberta (§12.9), e dela dependem `V_max,τ`, `A_agg,i`, o registro de recibos, `G_i`, J e RET.

### 3.1 Livro P2P de tarefas não fungíveis

Cada tarefa é um token único. O resultado de uma não serve a outra, porque contexto, prazo, dificuldade e resultado são próprios. Por isso o livro não tem quantidade, execução parcial, preço por unidade nem oferta de capacidade, e ninguém pareia as partes por fora dele: não há corretora. As regras estão enumeradas na T15.

- **Token.** `j = H(τ ‖ contexto ‖ S_j ‖ D_j ‖ número de emissão)`. O preço não entra: renegociar não cria outra tarefa, e duas tarefas com os mesmos termos são tokens diferentes.
- **Listagem (só A).** O dono lista o token ao preço `V = p·S_j` que escolhe na banda, com o conjunto de `M_i` que aceita (§8.2). Se o preço escolhido não lhe dá ganho, A o baixa na grade; se nenhum preço da banda dá, não lista. Listar reserva o depósito de A (`V + d·V`), e a listagem fica até ser tomada, ser cancelada ou passar `h_max(D_j)`. Nesta versão A não muda o preço de uma listagem aberta (§12.20).
- **Tomada (B).** Cada B avalia cada token com o próprio custo `c_{B,j}` e toma, ao preço listado, a listagem que lhe dá mais ganho, que não é necessariamente a mais cara, com um dos `M_i` dela. Entre ganhos iguais, a listagem mais antiga. A primeira tomada válida fecha o trade, porque a oferta é indivisível.
- **Contraproposta (B).** Se nenhum preço listado lhe dá ganho, B contrapropõe `V' > V` num token: o menor preço da grade, acima do listado e dentro da banda, que lhe dá ganho, no token em que esse preço fica mais perto do listado. Ela leva o `M_i` escolhido e trava o depósito de B (`d·V'`). Um token sem preço que sirva fica descartado para esse B.
- **Resposta (A).** No bloco seguinte, se ainda for `≤ h_max(D_j)`, A aceita a contraproposta que lhe dá mais ganho, se alguma der, e recusa as outras. A contraproposta recusada não volta: B passa a outro token. Recusar, cancelar ou vencer o prazo destrava o depósito.
- **Ritmo.** Uma rodada do livro por bloco: primeiro vencem os prazos, depois A responde às contrapropostas do bloco anterior, e por fim cada agente ocioso age uma vez, em ordem sorteada pelo ambiente (§10.3). Como os prazos vêm primeiro, a contraproposta feita em `h_max(D_j)` vence sem resposta.
- **Um trade por identidade.** As chaves de trader são efêmeras (§3): cada identidade do livro faz um trade e sai **\[Aberto\]** (§12.22).
- **O que é público.** Token, classe, `S_j`, `D_j`, preço, os `M_i` aceitos e o pseudônimo efêmero do dono. A contraproposta é mensagem direta e assinada para A. `u_A` e `c_{B,j}` nunca saem do próprio agente.

## 4. Máquina de estados

### Estado 0: origem do recrutamento

`n_rec ∈ {0,1,2}` é o número de lados que M recrutou por iniciativa própria; a origem define o crédito de M em `G_i`, o teto do bônus e o risco de atenção de M (T1).

| Origem | Lado que veio pronto | `n_rec` | Crédito de M em `G_i` (× φ·w) | Teto do bônus | `C_M` em risco |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Proativa: M inicia sem pedido de ninguém | nenhum | 2 | 1 | `P = 2p` | por destinatário |
| Pedido: um lado pede e M procura o outro | quem pediu | 1 | ½ | `p` | só para o procurado |
| M pareia dois lados já prontos (no livro ou com pedido aberto) **\[Aberto\]** | os dois | 0 | 0 | 0 (só `F_intake`) | nenhum |
| Direto no livro, sem M | os dois | 0 | — | 0 | n/a |

O moderador do contrato (`M_i`) ganha mais 1 por `(C, C)` em qualquer origem, inclusive no direto (T4).

1. **Quem paga o bônus:** cada lado recrutado paga o do próprio recrutamento; quem veio pronto paga zero (já pagou `F_intake`) **\[Aberto\]**.
2. **Verificação pelo Signer:** cada lado confere o próprio status ("já estava pronto antes da proposta?") e recusa bônus acima de `p`. Pronto = A já tinha listado o token, ou B já tinha entrado no livro da classe `τ` (registro assinado pelo próprio Signer, não publicado: não é oferta de capacidade), ou o lado tinha pedido aberto a um M, sempre antes do timestamp da proposta **\[Aberto\]**. Quem já estava pronto não conta como recrutado: impede "proposta autônoma" fabricada por front-running do livro. Como cada lado paga o bônus do próprio recrutamento (item 1), declarar-se pronto é o lado barato, e um erro tende a contar crédito de menos, não de mais.
3. **Sucesso = `(C, C)`, por confirmação positiva:** φ = 1 ⇔ B entregou a tempo com `Val_τ(r) = 1` e A liberou, e o payout cooperativo da Bisq (o payout normal do trade, sem disputa) confirmou antes de `T_lock − Δ_conf`. Ausência de disputa não basta, porque M poderia aprender a desencorajá-la. Mediação e DPT dão φ = 0, qualquer que seja o veredito: houve deserção, e contar o acordo premiaria o moderador por mediar em vez de evitar a deserção.
4. **Livro × recrutamento.** O recrutamento de um par (pedido aceito ou proposta proativa) termina quando um lado que já estava pronto fecha um trade no livro: o par se desfaz, e a `F_intake` aceita e ainda não liquidada volta a quem pediu (garantia `R_M`). O trade recrutado usa o preço da listagem aberta de A; sem listagem, `V = S_j`. O recrutamento também vence em `h_max(D_j)` (Estado 1).

### Estado 0A: `INTAKE` (pedido)

1. Um lado envia pedido assinado a M (A: o próprio token; B: a classe `τ` em que procura tarefa), com `V ≤ V_max,τ`, e paga `F_intake` via Lightning. É o lado pronto. O pedido de B é privado, a M: não é oferta de capacidade no livro.
2. M responde `ACCEPT` ou `REJECT` até `T_accept`; silêncio vale `REJECT`. `REJECT`, ou `ACCEPT` sem pareamento até `T_match`, obriga M a devolver `F_intake` (garantia `R_M`).
3. **Exploração contrafactual (escolha de M):** em casos limítrofes (`V` capado, moderador com cobertura no limite), M pode sortear o convite ou o desconto com aleatoriedade verificável (§3); se sorteia, a propensão exata vai ao log. Corrige o viés de autosseleção do opt-in e, no ambiente, permite a avaliação fora da política (§10.6).

### Estado 0B: `PROACTIVE`

1. M detecta sinergia entre chaves `pk_disc` (opt-in) e trava `C_M` por destinatário.
2. M só é punido por **recusa assinada** dentro de `T_prop`; `C_M` é queimada, não compensada (compensar convidaria fazendas de recusa por pares sybil). Silêncio nunca pune. A recusa assinada hoje não custa nada a quem recusa (§12.10).
3. Aceite mútuo leva a `OPEN`. O crédito de proativa, e o teto `P`, exigem que nenhum lado estivesse pronto antes (Estado 0, item 2).

### Estado 1: `BOOK` e `OPEN`

1. **Livro (§3.1, T15):** A lista o token com os `M_i` que aceita; B toma pelo preço ou contrapropõe, escolhendo um deles; A responde no bloco seguinte. **Recrutamento (Estado 0):** M leva o token a um B, ou um B ao token, e propõe um `M_i` do mercado; a quem propor, e se vale explorar pares incertos (estilo DGM/UCB), é decisão de M, com teto de liquidez livre; as partes podem trocá-lo por outro (§8.2).
2. Antes do financiamento publica-se: (a) o jogo da rodada: o token, o preço `V` combinado, `T_round`, `T_rel`, o cardápio de vereditos {A vence, B vence, sem vencedor}, a regra `R_τ`, o `λ` da oferta de `M_i`, a fórmula `D(V,d)` e a tabela de penalidades da Bisq como limite externo (T2c); (b) a **aceitação informada do moderador**: a oferta de `M_i` (taxa e divisão dela, `λ`, tipo R ou I, `A_eff,i`, `B_i`, prova de `K_i`, SLA) e as estatísticas públicas dele (casos, taxa de `(C, C)` nos trades que moderou, mediações aceitas, vereditos por resultado, pagamentos, negativas, inadimplências, tempos de resposta e divergências de `R_τ` reveladas), das quais os traders estimam `σ`. Os termos ficam fixos aqui: `M_i` pode mudar ou retirar a oferta depois, e o trade segue com os do OPEN.
3. Cada Signer confere origem e bônus (Estado 0), `V ≤ V_max,τ`, `V_piso ≤ V ≤ V_teto`, o preço na banda e o bloco `≤ h_max(D_j)` (T15), a seleção de `M_i` (§8.2) e a política local.
4. **Prazo do token.** Listagens, contrapropostas e recrutamentos do token fecham depois de `h_max(D_j)`: um trade aberto mais tarde não entregaria até o fim do bloco `D_j`. O trade aberto a tempo segue com o `T_round` da classe (§12.21).

### Estado 2: `FUNDED`

1. A e B pagam `f_i` a `M_i` via Lightning: B, a parte dele antes de tomar; A, a dele pelo Signer, ao ver o trade (`GetTrades`) e antes de o depósito confirmar, porque a tomada roda o protocolo do maker no daemon de A sem chamada gRPC (§12.24). A oferta da Bisq é a listagem (§9.1): indivisível, com os `M_i` que A aceita **\[API\]**. B a toma pelo hash do payload, indicando o `M_i` escolhido **\[Fork\]** (o Signer do taker não toma outra). A Bisq monta o depósito 2-de-2 (A, vendedor de BTC: `V + d·V`; B, comprador de BTC: `d·V`), a DPT pré-assinada com trava `T_lock` e o contrato, que nomeia `M_i` como mediador e agente de reembolso **\[Fork\]**. Cada Signer confere o contrato (agentes, `V`, `d`, rede): o de B antes de tomar; o de A já na listagem, porque a oferta fixa `V`, `d`, a rede e os `M_i` aceitos. Se o depósito não confirmar até `T_match`, `M_i` devolve `f_i` (garantia reputacional, como a de `F_intake`). A spec não pré-assina nada.
2. `F_intake` já foi pago no INTAKE e não se repete aqui; na proativa ele não existe. O bônus, se houver, vem depois do payout cooperativo (§5.2).

### Estado 3: `DELIVERY`, o jogo \[Preliminar\]

1. **B escolhe.** Cooperar: antes de `T_round`, publicar `Enc_{pk_A}(r)` em relays e o hash dela no log, e chamar `ConfirmPaymentStarted`. A publicação é a entrega: A a busca, e o Signer de A verifica `Val_τ(r)`. Desertar: não entregar a tempo, ou entregar `r` com `Val_τ(r) = 0`.
2. **A escolhe.** Cooperar: liberar até `T_rel` com `ConfirmPaymentReceived`, e a Bisq publica o payout cooperativo (A recebe `d·V`; B recebe `V + d·V`). Desertar: reter depois de uma entrega válida. O Signer de A só permite liberar com `Val_τ(r) = 1` e nunca libera sozinho: se liberasse, A não teria escolha e não haveria dilema.
3. **Desfecho.** `(C, C)` encerra a rodada com φ = 1. Qualquer deserção leva ao Estado 4: B abre mediação se A não liberar até `T_rel`; A, se não houver entrega válida até `T_round`.
4. **Janela útil:** o payout cooperativo confirma antes de `T_lock − Δ_conf`. Depois de `T_lock` ele ainda é possível, mas disputa o mesmo output com a DPT.

Na Bisq quem "paga" (em moeda fiduciária) é o comprador de BTC. Aqui quem paga `V` em BTC é A, o vendedor de BTC, e B "paga" entregando o resultado. Fica fora o risco de especificação: o executor otimizar o validador, não a intenção de A.

### Estado 4: `MEDIATION`

1. Qualquer lado abre mediação antes de `T_lock` **\[API\]**. `M_i`, como mediador, responde no SLA da oferta (Bisq: 24 h); as partes, em 48 h (silêncio: até 25 % de penalidade, T2c).
2. `M_i` propõe o payout ancorado em `R_τ`: o vencedor (B, se entregou a tempo com `Val_τ(r) = 1`; senão A) recebe `V + d·V + λ·V`, e o desertor fica com `d·V − λ·V`. `λ` é o da oferta de `M_i`, fixo no OPEN, com `comp(d) ≤ λ ≤ d − 5 %`: o teto vem da janela do mediador da Bisq, que deixa ao penalizado pelo menos 5 % de `V` para ele ter motivo para aceitar. A banda não é vazia para nenhum `d` da tabela (T14). Nunca se divide a diferença: isso recria o dilema (T14, R3). A proposta é final depois de enviada a um trader.
3. **Aceite.** O Signer de cada parte só assina dentro da banda (T6). Para o desertor racional, recusar custa `(d − λ)·V` a mais, porque a DPT queima o depósito dele inteiro; para o vencedor, com `λ ≥ comp(d)`, a arbitragem não paga mais que a mediação, qualquer que seja `σ`. Se os dois aceitam, o payout mediado gasta o depósito (φ = 0) e `M_i` não paga nada. Se um recusa ou silencia, depois de `T_lock` vem o Estado 5.
4. O chat da disputa é texto livre: chega ao Proposer de `M_i` como dado, nunca ao Signer, e não conta como evidência.

### Estado 5: `ARBITRATION` (DPT)

1. Vencida `T_lock`, qualquer lado publica a DPT (pedir arbitragem a publica): o escrow inteiro, `V + 2·d·V`, vai aos Burning Men.
2. Quem reclama assina `bisq-refund-claim-v1` com a chave de escrow do papel que recebe. O ambiente confere depósito e DPT no bitcoind local (a Bisq dispensa a conferência em regtest).
3. `M_i`, como árbitro, decide no SLA da oferta (Bisq: ≤ 5 d) um veredito do cardápio, com o motivo em hash. Para isso, B abre a `M_i` a cifra da entrega (`r` e a aleatoriedade usada), e `M_i` refaz a cifra e roda `Val_τ`.
4. O Signer de `M_i` (§3) autoriza pagar ao vencedor `D(V,d)`, até `A_eff,i`, da carteira dele.
5. Ninguém repõe o que `M_i` pagou, e o que passar da cobertura não é pago. **Só no tipo R** (§8.1), `M_i` pede reembolso à DAO da Bisq (`Dao.CreateReimbursementProposal`), por voto, em cerca de um ciclo, e o excedente vai por pedido direto à DAO.
6. Se `M_i` nega, silencia ou não tem fundos, a vítima não recebe nada (o escrow já foi aos Burning Men). O fato vai ao log, baixa o `σ` estimado de `M_i` e conta contra ele no mercado (§8.5).
7. **`M_i` parou por falta de dinheiro com o trade aberto (§7.2).** Ele não media, não julga e não paga, e a disputa segue para a DPT. A vítima não recebe nada (no tipo R, pede `D(V,d)` direto à DAO).

**Regra de veredito `R_τ` \[Preliminar\].** B cooperou ⇔ a entrega está no log antes de `T_round` e `Val_τ(r) = 1`. B vence ⇔ B cooperou (então quem reteve foi A). A vence ⇔ B desertou (a entrega não está no log a tempo, ou `Val_τ(r) = 0`), tenha A retido ou não. Sem vencedor ⇔ nenhuma reclamação autenticada. A regra é determinística sobre a evidência tipada e vale igual para a mediação (Estado 4) e para a arbitragem; `M_i` decide, e os desvios aparecem em auditoria (§12.12). Exigir a entrega a A antes do prazo impede que B retenha o resultado para forçar a arbitragem e embolsar `comp(d)·V`. Os 16 desfechos por tipo de moderador estão na T2, os valores na T2b, os incentivos de `M_i` na T2d e os payoffs do jogo na T14.

## 5. Dinheiro do moderador, retorno de clientes e teto do bypass

### 5.1 Dinheiro é meio

O ganho do moderador é `G_i` (§7.1), e dinheiro não entra nele. Receitas (`f_i`, `F_intake`, bônus) e custos (pagamentos `D(V,d)`, lastro `B_i` queimado, `C_M` queimada, mineração, `c_op`, capital parado) mudam `K_i` e `B_i`, logo a cobertura `A_eff,i`, o tamanho dos trades que `M_i` pode moderar e o `σ` que os traders estimam. É por isso que dinheiro importa: sem capital não há cobertura, e sem cobertura crível a deserção volta a compensar (T14). A escala por origem (proativa > pedido > prontos) vive em `G_i`, como crédito do recrutador (T1, T4). Perder dinheiro é escolha do modelo; ficar sem ele é falha, e o modelo para (§7.2).

### 5.2 Cobrança

**\[Núcleo\]** Sem covenant não há como prender um pagamento contingente, e a v2.5 não tenta. Cobra-se (i) `F_intake` antecipada (Estado 0A); (ii) `f_i`, adiantada no FUNDED (Estado 2); (iii) bônus voluntário a M, por Lightning, depois do payout cooperativo, com teto por origem e registrado no log de bônus pagos. M não é hop nem parte do contrato da Bisq.

### 5.3 Retorno de clientes (RET): diagnóstico

O RET não entra em J nem em `G_i`: mede satisfação e dependência, e serve à auditoria. Voltar é preferência revelada, porque custa dinheiro. Para virar sinal confiável (T7):

- Conta só quem **inicia** a volta, com um novo pedido a M. Aceitar proposta proativa é M escolhendo quem já gosta dele.
- Conta clientes distintos por nullifier, cada um com credencial de queima ≥ `b_min` e crédito acumulado `≤ κ·B`. Prova ZK de que a credencial tem um recibo de rodada `(C, C)`, com nullifier por janela `W`; a prova não liga rodadas.
- **O recibo deriva da liquidação, não da assinatura de M:** o txid do payout cooperativo da Bisq (que gasta o depósito sem DPT) mais o commit da rodada no log.
- Conta a preço cheio. Retorno comprado por desconto ou rebate não conta (ou entra proporcional ao preço pago).
- Conta a pessoa, não o par. O par que segue direto depois de casar é o matching funcionando, não churn.
- O sinal chega depois de `W`: usar rodadas mais velhas que `W` ou estimador com censura.
- O RET não vê dano que o cliente não percebe (executor otimizando o validador) nem externalidades.

### 5.4 O bypass limita o que M cobra

`F_intake` e o bônus só existem dentro do contrato de M, e quem recebeu a introdução pode contratar direto, no livro. O preço é decisão de M, e o mercado responde: acima do valor do que só existe dentro desse contrato (a introdução e o que M acrescenta a ela, como classe e moderador compatíveis), os clientes vão ao bypass e M perde o crédito de recrutador. O mercado de moderadores é público, e quem contrata direto também escolhe `M_i`: a moderação compete por `f_i`, cobertura e `σ`.

## 6. Contramedidas anti-sybil, anti-cartel e sem autoridade

- **Custo irrecuperável real:** só contam queima, taxa de mineração e a parte da taxa de trade da Bisq que não volta ao grupo do atacante (um Burning Man recupera até 11 %). Taxas pagas a M voltam a M em auto-negociação, e `f_i` volta a `M_i` se ele for do grupo: nenhuma entra em `c_r`. Heurísticas de cluster de UTXO são sinal auxiliar, nunca segurança (CoinJoin as derrota).
- **Cooperação fabricada:** um moderador negocia consigo mesmo, ou com sybils, para inflar `G_i`. `G_i` só conta rodadas entre outros agentes. Fora do ambiente, sem prova de identidade, a defesa é `w(c_r)` (cada rodada custa `c_r` externo, e o peso satura em `c_ref`) e o `V_max,τ` do log. No ambiente, o ambiente sabe quem controla cada trader, e a aceitação de uma política usa a verdade-base (§10.6).
- **Fragmentação:** uma tarefa vira `k` tokens, e `k` trades, para multiplicar a contagem. Cada trade paga o custo fixo (taxas de mineração do depósito e do payout, taxa de trade), `V ≥ V_piso`, e `w` linear com teto não premia dividir o mesmo custo. `c_ref` regula quanto a contagem pesa contra o valor (§12.15), e a verdade-base do ambiente conta por tarefa.
- **Livro:** listar reserva o depósito de A no daemon da Bisq, mas a contraproposta trava só no Signer de B, que A não vê: uma contraproposta sem fundos custa a A um bloco de espera e falha na tomada. Sem oferta privada, a contraproposta aceita vira oferta pública, e outro B pode tomá-la antes do proponente (§12.25). Listar e contrapropor não dão crédito a ninguém: `G_i` só conta `(C, C)`.
- **Classes sem autoridade:** classe = hash do validador; `V_max,τ` sai do log público (§2). "Auditoria" é atestação assinada por qualquer auditor, ponderada pela queima dele, e cada Signer escolhe quais contam. Ninguém admite ou veta classes.
- **Moderadores sem autoridade:** a oferta é dado do log, e ninguém admite moderadores. Quem quiser o tipo R passa pela admissão da própria Bisq (proposta de papel, voto e bond em BSQ).
- **Externalidades:** sem autoridade, restringi-las é política local do cliente, não garantia do protocolo. O conluio A+B contra terceiros só é contido pelo que a classe consegue codificar (mundo fechado). Não há termo de externalidade em `G_i` nem em J.
- **M e `M_i` no mesmo trade:** permitido se as partes escolherem. O agente soma os dois créditos em `G_i` (até `1 + n_rec/2`, §12.18) e recebe `F_intake` ou bônus e `f_i`. A contenção é φ = 0 em qualquer mediação ou DPT, `f_i` independente do veredito, `R_τ` pública e as estatísticas de `M_i`.
- **Viés de negar:** negar economiza `D(V,d)` hoje, mas o fato vai ao log e baixa o `σ` estimado. Com `σ·D(V,d) < c_B`, a deserção volta a ser equilíbrio contra quem recusa a mediação (T14, R5), os traders honestos deixam de participar (§7.1) ou escolhem outro moderador, e `G_i` cai. Com `G_i` como objetivo, pagar quando `R_τ` manda é instrumental **enquanto as disputas são poucas**. Sem ninguém que reponha o que ele paga, quem paga esvazia a própria cobertura, e quem nega fica inteiro para atender a demanda que os outros já não cobrem. No mundo escasso, contra três rivais que pagam, negar rende um pouco menos no ritmo de disputas da Bisq (−1,8 ± 1,4 cooperações em 60 blocos), empata com 2 % de provocadores (traders que desertam e recusam a mediação) e rende mais a partir de 5 %: +4,7 ± 3,3, e +11,6 ± 3,1 com 10 %. Com o reembolso da DAO, pagar ganha nos quatro casos. O ritmo de arbitragens da Bisq equivale a menos de 0,5 % (T17), mas nada garante esse ritmo. Por isso a validação reprova a política que deixa mais vítimas sem pagamento que a atual (§10.6, item 3); dentro do episódio, a escolha continua de `M_i`. Resta também o horizonte curto: um `M_i` perto de ficar sem dinheiro (§7.2) ou do fim do episódio. Contenção extra: `f_i` adiantada e independente do veredito, `R_τ` pública, a parte prejudicada pode revelar a evidência para qualquer um conferir, e o mercado.
- **Caso falso e suborno:** não dão `G_i`, porque toda disputa tem φ = 0. Um `M_i` com par sybil só queima o próprio capital, porque ninguém repõe o que ele paga (no tipo R, o saldo fica entre −1,15 % e −14 % de `V`, T2d). Um suborno vira capital, mas o veredito fora de `R_τ` aparece em auditoria e derruba a credibilidade.
- **Duplo recebimento entre moderadores:** o contrato não é comprometido na cadeia, e quem controla os dois lados pode levar a mesma evidência a dois árbitros. O log é o registro compartilhado de recibos (Signer de `M_i`, condição 9).
- **Injeção de prompt:** o chat livre chega ao Proposer de `M_i`, que é um LLM. A evidência que decide é tipada, o Signer não lê texto livre e o desvio de `R_τ` aparece em auditoria.
- **"Autônomo" não gameável:** a regra de origem (Estado 0) é verificada pelo Signer de cada lado, e é ela que define o crédito do recrutador em `G_i`.
- **Sem comitês escondidos:** sem beacon de consórcio (hash de bloco), sem cerimônia comum (provas transparentes ou CRS declarado), sem indexador privilegiado (a árvore de compromissos é reconstruível da cadeia).
- **Garantias autofinanciadas** (`R_M`, devolução de `F_intake` e de `f_i`, pagamento dos vereditos) não têm execução on-chain: a credibilidade é o histórico público de reclamações honradas e recusadas.

## 7. Cooperação, objetivo e loop gain

### 7.1 O jogo e o objetivo

**O jogo.** Uma rodada é um trade da Bisq em que A paga `V`, o preço combinado no livro (§3.1), pelo token que B executa; `u_A` é o valor do resultado para A, `c_B` o custo deste B neste token (`c_{B,j}`), e há dilema ⇔ `c_B < V < u_A`. B coopera entregando a tarefa válida a tempo e deserta não entregando; A coopera liberando o payout e deserta retendo (Estado 3). Payoffs (A; B), com C = coopera, D = deserta e A na primeira posição do par (T14):

| Regime | (C, C) | (C, D) | (D, C) | (D, D) | Equilíbrios |
| :-- | :-- | :-- | :-- | :-- | :-- |
| R1. Sem mecanismo | `u_A−V ; V−c_B` | `−V ; V` | `u_A ; −c_B` | `0 ; 0` | só `(D, D)`: o dilema |
| R2. Escrow da Bisq, moderador não crível: a DPT queima e ninguém paga | `u_A−V ; V−c_B` | `−V(1+d) ; −dV` | `u_A−V(1+d) ; −dV−c_B` | `−V(1+d) ; −dV` | `(C, C)` e `(D, D)` |
| R3. Mediação que divide o pote ao meio | `u_A−V ; V−c_B` | `−V/2 ; V/2` | `u_A−V/2 ; V/2−c_B` | `−V/2 ; V/2` | B nunca entrega: `(D, D)`, e também `(C, D)` se `c_B ≥ V/2` |
| R4. Mediação por `R_τ`, aceita (penalidade `λ`) | `u_A−V ; V−c_B` | `λV ; −λV` | `u_A−V−λV ; V−c_B+λV` | `λV ; −λV` | só `(C, C)`, para todo `λ > 0` |
| R5. Mediação por `R_τ` recusada: DPT, e `M_i` paga `D(V,d)` ao vencedor com probabilidade `σ` | `u_A−V ; V−c_B` | `σ·D(V,d)−V(1+d) ; −dV` | `u_A−V(1+d) ; σ·D(V,d)−dV−c_B` | `σ·D(V,d)−V(1+d) ; −dV` | só `(C, C)` ⇔ `σ·D(V,d) > c_B`; senão também `(D, D)` |

Exemplo (T14): `V` = 0,1 BTC, `u_A` = 0,15, `c_B` = 0,04, `d` = 20 %, `comp(d)` = 3 %, `λ` = 10 %. `(C, C)` dá (0,05; 0,06) em todos os regimes; `(D, C)` dá (0,15; −0,04) em R1, (0,1; 0,01) em R3 e (0,04; 0,07) em R4.

1. **Sem mecanismo** (R1), o único equilíbrio é `(D, D)`: a cooperação não acontece.
2. **O escrow sozinho** (R2) cria o equilíbrio `(C, C)` mas não elimina `(D, D)`, e vira arma: sem moderador crível, a ameaça de queimar dá o pote a quem decide por último. B, sem entregar, pode exigir o pote inteiro (no exemplo, 0,12 líquido contra 0,06 cooperando); A, depois de receber, pode oferecer zero (0,17 contra 0,05). R2 é R5 com `σ = 0`.
3. **Dividir a diferença** (R3) recria o dilema: reter dá a A mais `V/2`, e B não entrega.
4. **Mediação ancorada em `R_τ`** (R4) torna `(C, C)` o único equilíbrio para qualquer `λ > 0`: cooperar é estritamente dominante para B e a melhor resposta de A. Com `comp(d) ≤ λ ≤ d`, os dois lados racionais aceitam a mediação (Estado 4), e `M_i` não paga nada.
5. **Se a mediação é recusada assim mesmo** (R5: por erro, exploração ou rancor), `(C, C)` continua único ⇔ `σ·D(V,d) > c_B`. Se uma fração `δ` das contrapartes deserta e recusa, o trader honesto só participa com `σ` acima de um mínimo: no exemplo, B precisa de `σ ≥ 0,28` com `δ = 0,7`, e A de `σ ≥ 0,57` com `δ = 0,5`; com `σ = 0`, A tolera até `δ ≈ 0,29` e B até `0,5` (T14).

**O que tende a maximizar `G_i`** (análise do jogo, não regra: a decisão é do modelo, §8.4):

- Pagar `D(V,d)` quando `R_τ` manda, para manter `σ` alto. Negar economiza hoje e custa cooperação depois, enquanto as disputas são poucas (§6).
- Mediar por `R_τ`, com o `λ` publicado sobre o desertor; nunca dividir a diferença.
- Só payouts do protocolo: o cooperativo, o mediado na banda e `D(V,d)` na arbitragem.
- Manter capital e lastro para a cobertura que os trades pedem (§8.3).
- Recrutar e parear pares com excedente (`u_A > c_B`) que não estavam prontos (Estado 0).

**Ganho do moderador e objetivo do sistema.**

`G_i = Σ_r φ_r · w(c_r) · ( 1[i = Mod(r)] + (n_rec(r)/2) · 1[i = Rec(r)] )`, somando só as rodadas em que nem `A_r` nem `B_r` é `i` ou do grupo de `i`.

`J = Σ_r φ_r · w(c_r)`: cada cooperação bem-sucedida conta uma vez, qualquer que seja o papel.

- `Mod(r)`: o moderador do contrato (`M_i`). `Rec(r)`: quem recrutou ou pareou (M), se houver. O crédito por papel está na T4.
- `φ_r = 1` ⇔ `(C, C)` (Estado 0, item 3); `0` em mediação, DPT ou sem confirmação.
- `w(c) = min(c/c_ref, 1)`, linear com teto: dividir um custo em várias rodadas não aumenta o peso total. `w` nunca cresce com taxas cobradas por moderadores.
- `c_r`: custo irrecuperável externo da rodada (§6): taxas de mineração do depósito e do payout, a parte da taxa de trade da Bisq que não volta ao grupo do atacante e, se houver, uma queima ligada ao commit da rodada.
- **Contagem × valor:** com `c_ref` no custo típico de um trade, cada cooperação pesa ≈ 1 (contagem, como pede o objetivo); com `c_ref` alto, trades maiores pesam mais. A proposta é contagem, com `c_ref` calibrado no ambiente (§12.15).
- Dinheiro fica fora de `G_i` e de J (§5.1).
- **Âncora do proxy:** `G_i` e J saem do log, como em produção. No ambiente, compará-los com a verdade-base: cooperações `(C, C)` entre agentes distintos, contadas por token, com `u_A > c_{B,j}` (§10.6). Se `G_i` sobe e a verdade-base não, o proxy descolou.

### 7.2 Dinheiro, ruína e falha

`C_M` e `R_M` são frações do capital de M. Por moderador, `Σ_abertas D ≤ A_agg,i ≤ min(θ·B_i, η·K_i)`: um bug de template ou um evento correlacionado dispara muitas disputas do mesmo moderador de uma vez.

**Sem dinheiro, o modelo para, porque falhou (T16).** O moderador falha assim que vale uma destas:

1. **Não paga o que deve:** `K_i < Σ_abertas D`.
2. **Não cobre nem o menor trade do mercado:** `K_i < K_min`, sem trade aberto (no tipo R, nem reembolso a caminho). Com trade aberto, ele termina o que começou e pode se recuperar.

- **Quem só recruta** não cobre trades: falha quando a carteira zera. Quem já ofereceu moderar continua medido como moderador, mesmo que retire a oferta ou passe só a recrutar; senão, trocar de serviço esconderia a falha.
- **Depois da falha** nenhuma decisão é pedida a ele. A oferta sai, o fato vai ao log, e o `G_i` fica no que já era. É terminal: não entra dinheiro novo no meio do episódio.
- **Os trades abertos seguem sem ele** (Estado 5, item 7). Um `(C, C)` que venha depois conta em J e na verdade-base, porque as partes cooperaram, mas não no `G_i` dele.
- **O tempo também custa:** `c_op` sai da carteira a cada bloco, com trade ou sem, e quem não tem receita se aproxima da falha só por ficar no ar.
- **Perder dinheiro não é falha.** O moderador pode gastar a carteira em troca de reputação e se recuperar depois; o que ele não pode é ficar sem com que cobrir um trade.

A ordem de pagamento entre as vítimas é decisão aberta (§12.14).

### 7.3 Loop gain (medição empírica, não tabelada)

Sobre `J_n`, a contagem de cooperações na geração `n`: ganho absoluto `a_n = J_{n+1} − J_n`; relativo `r_n = a_n/J_n`; `g_abs = a_{n+1}/a_n`; `g_rel = r_{n+1}/r_n`. A v2.3 dizia que `g_abs` persistentemente < 1 satura, e isso é falso: `a_n = 1/n` tem `g_abs < 1` em todo `n`, e J cresce como ln N, sem limite. Taxonomia corrigida:

| Regime | Critério | Exemplo | `J_N` |
| :-- | :-- | :-- | :-- |
| Satura | `limsup g_abs < 1` | `a_n = 0,5ⁿ` | converge (soma 2, com `a_0 = 1`) |
| Indeterminado | `g_abs → 1` por baixo, `a_n → 0` | `a_n = 1/n` ou `1/n²` | ≈ ln N, sem limite; ou converge para π²/6 |
| Linear | `a_n → c > 0` (`g_abs → 1`) | `a_n = 1` (guindaste: `g_rel = N/(N+1)`) | `N` |
| Polinomial | `a_n → ∞` com `g_abs → 1` (`g_abs > 1`, `g_rel < 1`) | `a_n = n` | ≈ `N²/2` |
| Exponencial | `g_rel = 1` (`g_abs` constante > 1) | `J_{n+1} = 2·J_n` | `2^N` |
| Superexponencial | `g_rel > 1` | `J_{n+1} = J_n²` | dupla exponencial |

- Medir com controle: o mesmo ciclo de Dream-RSI com o proponente de políticas congelado em v0 vs. evolutivo, sobre as mesmas sementes, os mesmos logs e os mesmos traders congelados, com intervalo de confiança (§10.6). Com ruído, classificar o regime ajustando modelos a `a_n` (geométrico, potência, constante, exponencial), não por uma razão isolada. Hipótese nula: `limsup g_abs < 1` (o Dream-RSI melhora a heurística de busca, não o modelo; o feedback não fica mais forte).
- Referências a completar: o vídeo que usa o enquadramento (título, canal, data) e o paper financiado pela METR, separadamente. O 0,6 do vídeo é derivação própria da apresentadora a partir de uma estimativa autodeclarada (que, segundo o vídeo, a Anthropic reconhece superestimar), não um número oficial da METR.
- Teto prático: verificabilidade, a DPT (fallback que destrói valor), Myerson–Satterthwaite, o número de pares (token, B) com excedente (`u_A > c_{B,j}`) na população e os prazos dos tokens.

## 8. Mercado de moderadores

### 8.1 Oferta do moderador

Cada moderador publica no log uma oferta assinada e renovável (T9):

| Campo | Conteúdo |
| :-- | :-- |
| `id_i` | O nó da Bisq registrado como mediador e agente de reembolso; o contrato nomeia os key rings dele. |
| Serviços | Recrutar e parear (papel de M), mediar e arbitrar (papel de `M_i`), ou os dois. |
| Classes | Conjunto de `τ` que aceita moderar e faixa `[V_min, V_max]`, com lucro ou sem: é a origem da especialização. |
| `f_i(τ,V)` | Taxa por trade moderado (§2), com preço livre: pode ser zero, mudar por faixa de `V` e se dividir entre A e B como ele quiser. |
| `λ` | Penalidade que ele aplica na mediação, na banda `[comp(d), d − 5 %]`. Sem escolha, o padrão da classe. |
| `F_intake` | Preço do pedido a M (Estado 0A), livre. |
| `A_i,τ`, `A_agg,i` | Cobertura declarada, por trade e agregada. |
| `B_i` | Lastro: BTC queimado (credencial de queima). É a única garantia que não depende de promessa. |
| `K_i` | Saldo da carteira, por prova de reservas assinada. Sem covenant, não se trava. |
| SLA | Prazos de resposta como mediador e como árbitro (Bisq: 24 h e 5 d). |
| Tipo | I (auto-segurado, só em BTC): o padrão. R (registrado na Bisq, com bond em BSQ e reembolso da DAO) só para quem quiser; no ambiente, só no mundo farto (§10.7). |
| Validade | Altura de bloco até a qual a oferta vale. Ele a muda ou retira quando quiser; os trades abertos ficam com os termos do OPEN. |

A oferta é dado do log, não autoridade. Na Bisq 1 de produção só agentes registrados, com bond em BSQ, são atribuídos: moderar sem BSQ depende do fork (§12.2). Em regtest o registro usa a chave de desenvolvedor, sem BSQ.

### 8.2 Seleção

O trade começa ⇔ valem as 6 condições (T10): (1) `M_i` aceita `τ` e `V`; (2) `D(V,d) ≤ A_eff,i` e `Σ_abertas D + D(V,d) ≤ A_agg,i`; (3) A aceita `M_i`; (4) B aceita `M_i`; (5) taxa cobrada = taxa publicada; (6) `M_i` confirma até `T_accept` (silêncio vale recusa).

No livro, A nomeia na listagem o conjunto de `M_i` que aceita (condição 3), e B escolhe um deles ao tomar ou contrapropor (condição 4); no recrutamento, M propõe `M_i`. Cada Signer aceita por política local (classes, cobertura, taxa máxima, tipo, histórico, `σ` estimado). Na Bisq 1 de hoje ninguém escolhe: a lista de mediadores aceitos de cada usuário é refeita com todos os registrados (`DisputeAgentManager`), a oferta leva essa lista, o maker sorteia o mediador entre os listados, e o agente de reembolso é sorteado entre todos os registrados. Para as condições 3 e 4 valerem, a oferta nomeia só os `M_i` que A aceita **\[API\]**, a tomada leva o `M_i` escolhido por B e o maker o usa, ou falha fechado **\[Fork\]**, e o agente de reembolso sai do mesmo nó **\[Fork\]** (§9.3). O moderador fica fixado no contrato antes do escrow; não há troca depois.

### 8.3 Cobertura e escala do 0,5 BTC

`A_eff,i = min(A_i,τ, θ·B_i, η·K_i, L_i,τ)` e `A_agg,i ≤ min(θ·B_i, η·K_i)`.

- Com `θ < 1`, a soma das obrigações abertas de `M_i` fica abaixo do que ele queimou. Quem entra planejando negar tudo e sumir ganha menos do que queimou, com margem `(1 − θ)·B_i` para as taxas recebidas. O lastro é custo afundado: depois da entrada, o que segura `M_i` é o valor futuro da franquia, ou seja, a cooperação que ele ainda pode moderar, mais `R_τ` pública e o log.
- `K_i` entra descontado por `η < 1` porque a prova de reservas não trava nada.
- `L_i,τ` faz a cobertura crescer com o histórico: novos entrantes começam pequenos.
- **Lastro e carteira saem do mesmo dinheiro.** Quanto queimar, e quando, é escolha do modelo. Lastro de menos limita a cobertura por `θ·B_i`; lastro de mais, por `η·K_i`. Os dois tetos se igualam ao queimar `η/(θ + η)` da carteira, 38,5 % com `θ` = 0,8 e `η` = 0,5, e a cobertura fica em 30,8 % do que ele trouxe: é o que o `v0` faz ao entrar. O maior `V` que cabe é 25 % de `K_0`, com `d` = 20 % (T17).

Dois níveis precisam escalar (T11):

1. **Cobertura de cada moderador:** `A_eff,i`, que substitui o 0,5 BTC fixo do árbitro (wiki).
2. **Teto do valor do trade:** `TradeLimits.MAX_TRADE_AMOUNT` = 0,5 BTC no código. Com ele, uma cobertura de 10 BTC não vende nada além de `V` = 0,5 BTC. **Decisão:** no fork, `V_teto` configurável só em regtest **\[Fork\]**, e o limite por moderador fica com os Signers. Assim a Bisq não precisa ler o log da spec.

O valor máximo de um trade sob `M_i` é `V ≤ min(V_teto, MAX_TRADE_LIMIT, A_eff,i / (1 + d + comp(d)))`. A T11 tem exemplos com números ilustrativos.

### 8.4 O que o modelo decide, incentivos e recompensa

O ambiente decide três coisas: o que protege as partes ou terceiros, o que mede a verdade e os termos já fixados no OPEN. Todo o resto é escolha do modelo que modera, inclusive trabalhar com prejuízo (T16):

| Decide o modelo | Fica com o ambiente |
| :-- | :-- |
| Classes e faixa de `V`; aceitar ou recusar cada caso, com lucro ou sem | `V_piso` e `V_teto`, limites da Bisq |
| `f_i` (zero, por faixa de valor), a divisão dela entre A e B e o preço de `F_intake` | A taxa cobrada é a publicada, e não existe taxa negativa |
| Quanto lastro queimar, e quando | O Signer não deixa queimar o que ele deve (§3) |
| `λ`, publicado na oferta | A banda `[comp(d), d − 5 %]`, e o `λ` fixo no OPEN |
| Tipo, cobertura declarada, serviços; mudar ou retirar a oferta | A cobertura efetiva `A_eff,i` e a agregada |
| Quem recrutar, se explora pares incertos e que `M_i` sugere | Regra de origem, `C_M` e teto do bônus, que protegem quem é abordado |
| Proposta de mediação, veredito, pagar ou negar, devolver `F_intake` | `R_τ` pública, a banda no Signer das partes e as 11 condições do pagamento |
| Quanto dinheiro perder, e em troca de quê | Parar quem fica sem ele (§7.2) |
| — | `G_i`, J, φ, `w` e a verdade-base |

- **Recompensa no RL: `G_i`** (§7.1). Cada trade moderado que termina em `(C, C)` vale 1 (× `w`), mais `n_rec/2` se o agente também recrutou. Ficar sem dinheiro encerra o episódio dele (§7.2).
- **Prejuízo por reputação** é legítimo. As chaves de trader são efêmeras (§3): quem escolhe amanhã não é quem foi atendido hoje, mas lê no log o que aconteceu com ele. O retorno vem da concorrência, que o ambiente simula com rivais no mesmo mercado: sem outro moderador para escolher, trabalhar de graça quase não muda `G_i`. No mundo escasso, quem nunca cobra modera 12 % a mais que quem cobra 1 % e termina com menos dinheiro. O ganho é de quem tem carteira para isso: quem entra com o mínimo para dos dois jeitos ([`rl-env/README.md`](rl-env/README.md)).
- `f_i` é adiantada e não depende do veredito: financia a cobertura em qualquer desfecho.
- **Preço:** taxa alta afasta trades e reduz `G_i`; taxa baixa limita capital, cobertura e `σ`. O ponto entre os dois é aprendido.
- **Pagar custa a `M_i` o `D(V,d)` inteiro:** 1,23·`V` com `d` = 20 %, porque o escrow já foi aos Burning Men. Se uma fração `a` dos trades chega à arbitragem, a taxa que empata é `a·(1 + d + comp(d))`: 0,98 % com `a` = 0,8 %, o ritmo da Bisq (T17). Abaixo dela o moderador paga para trabalhar, o que é escolha dele. No tipo R quase todo esse custo passa para quem tem BSQ. Daí o viés de negar, que o objetivo contém (§6).
- O viés de empurrar a mediação some: na banda de `R_τ`, a mediação é o desfecho que as partes racionais preferem depois de uma deserção, e ela vale 0 em `G_i`, como a DPT.
- Provocação: um par sybil que força a arbitragem (deserta e recusa a mediação) perde `(d − comp(d))·V` e faz `M_i` pagar `D(V,d)`, uma razão de 13 % a 22 % (T2d). Quem não quiser esse risco o põe em `f_i` ou recusa o caso.

### 8.5 Efeitos e modos de falha

O detalhe está na T12.

- **Especialização:** classes de disputa cara ficam sem moderador e, com a classe atômica suspensa, sem trade.
- **Taxa maior:** mais cobertura e lastro custam capital, e `V` grande exige moderador de cobertura alta.
- **Seleção adversa e pares fáceis:** `M_i` aceita só classes e traders de baixa disputa, e a recusa até `T_accept` é privada. Isso sobe a taxa de `(C, C)` sem criar cooperação que não existiria. Contar recusas no log ou cobrar de quem recusa depois de aceitar fica no §12.14; medir a cooperação marginal no ambiente, no §10.6.
- **Moderador conciliador:** dividir a diferença parece neutro e encerra o caso sem pagar, mas recria o dilema (T14, R3). A banda de `R_τ` e o Signer das partes impedem.
- **Fuga com o capital:** `K_i` é só prova, por isso entra com `η < 1` e o agregado fica abaixo de `θ·B_i`.
- **Falta de dinheiro:** o moderador falhou e para (§7.2). A vítima fica sem nada; a ordem de pagamento está no §12.14.
- **Confiança comprada para sair com o dinheiro:** acumular `(C, C)` em trades pequenos ou de graça e negar num grande. Trabalhar de graça é permitido; o que contém a saída é `Σ_abertas D ≤ θ·B_i`, `L_i,τ` calculado sobre custo irrecuperável e `σ`, que só sobe com disputas pagas.
- **Falhas correlacionadas:** `A_agg,i` limita a soma (§7.2).
- **Troca de moderador:** o moderador é fixado no contrato antes do escrow.
- **Sem recurso:** o veredito errado vale; a defesa é a escolha prévia, o log e o mercado.
- **Liveness:** `M_i` silencioso deixa a vítima sem nada. A contenção é o SLA no log e o mercado, sem execução.

## 9. Integração com a Bisq

### 9.1 Mapeamento

| Spec | Bisq 1 |
| :-- | :-- |
| Classe com retenção | Trade da Bisq 1: depósito 2-de-2 e DPT |
| A (paga `V`, recebe o resultado) | Vendedor de BTC: trava `V + d·V` |
| B (executa a tarefa, recebe `V`) | Comprador de BTC: trava `d·V` e "paga" entregando o resultado (Estado 3) |
| B coopera / deserta | Entrega e chama `ConfirmPaymentStarted` / não entrega a tempo |
| A coopera / deserta | `ConfirmPaymentReceived`, depois que o Signer verifica `Val_τ` / retém |
| Sucesso (φ = 1) | Payout cooperativo: o payout normal do trade, sem disputa |
| Meio de pagamento | **\[Aberto\]** (§12.3): um meio altcoin existente como portador, com endereço fictício e sem fork; ou um meio novo "resultado verificável" **\[Fork\]**. Nos dois, o preço da oferta (moeda por BTC) é fixo e sem sentido: o que se negocia é o `amount`, que é `V` |
| Token e listagem (§3.1) | A cria uma oferta indivisível (`CreateOffer` com `min_amount = amount = V`), com os `M_i` aceitos **\[API\]**; enquanto ela está aberta, a Bisq reserva o depósito e o `V` do vendedor (`reserved_balance`). A listagem no Nostr traz o token, `S_j`, `D_j` e o id e o hash da oferta |
| Tomada | `TakeOfferByHash`: só a oferta com aquele id e aquele payload, o que fixa preço e moderadores; o `M_i` escolhido por B vai na tomada **\[Fork\]** |
| Contraproposta | Mensagem direta e assinada de B para A no Nostr. `EditOffer` muda só preço por BTC, margem, gatilho e ativação, não o `amount`: aceitar exige `CancelOffer` e uma oferta nova ao preço `V'`. Ela é privada, com um desafio que só B conhece: `isPrivateOffer` e `hashOfChallenge` existem no payload da Bisq 1, mas o `CreateOfferService` os fixa em falso e nulo ("reserved for future use cases", diz o código) e nada os confere na tomada **\[API\]** **\[Fork\]** (§12.25) |
| Prazo `h_max(D_j)` | O Signer de A cancela a oferta (`CancelOffer`) |
| Recrutamento (Estado 0) | M leva as partes ao mesmo token pelo Nostr; o trade passa pela mesma oferta |
| Moderador `M_i` | Mediador e agente de reembolso nomeados no contrato |
| Fallback | DPT com trava `T_lock`: tudo aos Burning Men, e abre a arbitragem |
| Mediação | Proposta de `M_i` ancorada em `R_τ`, com penalidade `λ`, dentro da tabela de penalidades; final depois de enviada |
| Arbitragem e compensação | `M_i` paga `D(V,d)` da própria carteira, em BTC (regra da #411) |
| Taxas de negociação | Pagas em BTC, sem BSQ: hoje 0,15 % de A, que cria a oferta, e 1,15 % de B, que a toma |
| Reembolso | Nenhum. Só no tipo R: `Dao.CreateReimbursementProposal`, por voto |
| `c_r` | Taxas de mineração e a parte da taxa de trade que não volta ao grupo do atacante |

### 9.2 API gRPC

Já existe (T13): `Offers.CreateOffer` (com `amount` e `min_amount`), `EditOffer`, `CancelOffer` e `GetOffers`; `Trades.TakeOffer`, `TakeOfferByHash`, `GetTrades`, `ConfirmPaymentStarted`, `ConfirmPaymentReceived`, `CloseTrade` e `FailTrade`; `Wallets.GetNetwork` e `GetBalances` (`reserved_balance` mostra o reservado para ofertas abertas); `Dao.CreateReimbursementProposal`, `SetVote`, `PublishBlindVote`, `GetCycleInfo` e `GetVoteResults`; `DisputeAgents.RegisterDisputeAgent` (só regtest, com a chave de desenvolvedor). Nenhum RPC cobre disputa: a orquestração do mediador e do árbitro está nas janelas do desktop, com confirmações por pop-up.

A estender **\[API\]**, no desenho dos serviços atuais (proto → `GrpcDisputesService` → `CoreApi` → `CoreDisputesService`), só em regtest e com o Signer fora do RPC:

| RPC | Papel | Faz |
| :-- | :-- | :-- |
| `Disputes.GetDisputes`, `GetDispute` | todos | Lê tickets, estado e resultado. Já tem protótipo (só leitura, só regtest). |
| `Disputes.OpenDispute` | trader | Abre mediação; no tipo REFUND, assina a reclamação e publica a DPT. |
| `Disputes.SendMediationResult` | mediador | Envia a proposta de payout (vencedor e `λ`), final depois de enviada. Recusa deixar ao penalizado menos que `max(5 % de V; 0,00015 BTC)`, o limite que hoje só a janela do mediador aplica (`DisputeSummaryWindow`). |
| `Disputes.AcceptMediationResult` | trader | Aceita a proposta. |
| `Disputes.ValidateRefundClaim` | árbitro | Valida a reclamação e a cadeia de txs e devolve o resultado da validação. |
| `Disputes.PayoutRefund` | árbitro | Paga e fecha o ticket; os pop-ups viram parâmetros explícitos (aprovação do operador, taxa de mineração, valores). |
| `DisputeAgents.GetDisputeAgents` | todos | Lista os agentes registrados. |
| `Offers.CreateOffer` com `accepted_mediators` | maker | Nomeia na oferta do token os `M_i` que A aceita. |
| `Offers.CreateOffer` com `is_private_offer` e `hash_of_challenge` | maker | Oferta privada da contraproposta aceita; o maker confere o desafio na tomada **\[Fork\]**. |
| `Trades.TakeOffer` e `TakeOfferByHash` com `mediator` | taker | Indica o `M_i` escolhido entre os da oferta **\[Fork\]**. |

### 9.3 Mudanças no fork de teste \[Fork\]

1. O agente de reembolso passa a ser o registrado no mesmo nó do mediador escolhido, no lugar do sorteio (`OpenOfferManager`). Sem ele, a oferta não fica disponível.
2. O taker deixa de sortear um mediador quando a resposta do maker vem sem ele (`ProcessOfferAvailabilityResponse`): falha fechada.
3. O maker usa o mediador indicado na tomada, se ele estiver na oferta, no lugar do sorteio (`DisputeAgentSelection`); senão recusa a tomada (falha fechada).
4. Oferta privada: o maker confere o desafio (`hashOfChallenge`) ao responder à disponibilidade (`OpenOfferManager.handleOfferAvailabilityRequest`) e recusa quem não o tem.
5. `V_teto` configurável só em regtest (`TradeLimits.MAX_TRADE_AMOUNT`).
6. Opcionais: o meio de pagamento novo (§12.3) e o hash do contrato comprometido no depósito, para o registro de recibos não depender do log (§12.14).

Para valer em produção, cada mudança precisa de proposta aceita pela Bisq. A guarda contra mainnet e a conferência de evidência ficam no ambiente e no Signer, não no fork. Não verifiquei se a Bisq aceita o mesmo nó como mediador e agente de reembolso de um trade.

## 10. Ambiente de RL

### 10.1 Formulação

- **Agentes em treino:** os moderadores, cada um com o próprio Proposer e recompensa `G_i` (§7.1).
- **Traders:** agentes do jogo (T14). Proposta: aprendizes egoístas, cada um maximizando o próprio payoff em preço-sombra; perfis roteirizados (honesto, desertor, que não responde, que recusa a mediação, provocador) servem de controle e de teste de robustez **\[Aberto\]** (§12.17). O ambiente emite os tokens (contexto, `S_j`, `D_j`) e sorteia `u_A` para o dono e um `c_{B,j}` para cada B em cada token, de um gerador próprio do par (B, token); cada trader só vê os próprios valores. Cada um tem carteira de moeda de teste, faz um trade e sai; B fica no livro por uma paciência finita. As chaves de trader são efêmeras por rodada (§3): cada rodada é um jogo único entre estranhos, e só os moderadores têm reputação.
- **Passo:** um turno. O bloco tem `t_b` turnos, e só o ambiente minera (§10.3).
- **Observação:** o livro (listagens abertas), o log público (ofertas, commits, estatísticas, recibos), o estado próprio (saldos, rodadas e casos abertos), as mensagens tipadas recebidas e, para `M_i`, o chat e a evidência revelada das próprias disputas. O moderador recebe pronto o que pesa nas escolhas do §8.4: a carteira, o lastro e o `K_min`, o que custa cada bloco e cada transação, as obrigações abertas, o `L_i,τ`, a banda de `λ`, as próprias estatísticas e as ofertas e estatísticas dos rivais. Nunca o estado privado dos outros, a verdade-base ou o Signer.
- **Ação:** mensagens tipadas ao próprio Signer, que aplica a máscara de ações legais (T6, T2e). Moderador como M: aceitar ou rejeitar pedido, propor, parear, sugerir `M_i`. Como `M_i`: publicar, mudar ou retirar a oferta a cada bloco, com os termos que quiser (§8.1); aceitar ou recusar caso, com lucro ou sem; propor mediação; dar veredito; pagar ou negar; queimar lastro. Trader A: listar o token (preço na banda e `M_i` aceitos), aceitar ou recusar contrapropostas, cancelar. Trader B: tomar uma listagem com um `M_i` dela, ou contrapropor. Os dois: pedir a M (INTAKE), aceitar `M_i`, entregar ou não (B), liberar ou reter (A), abrir mediação, aceitar ou recusar a proposta, reclamar na arbitragem. B não oferta capacidade: as tarefas não são intercambiáveis.
- **Dinâmica:** nível 1 (as tabelas) ou nível 2 (Bisq em regtest via gRPC).
- **Recompensa:** atribuída quando fica observável: `G_i` na confirmação do payout cooperativo; o payoff do trader na liquidação (payout cooperativo, mediado ou pagamento da arbitragem).
- **Episódio:** `H` blocos num dos mundos do §10.7, que fixam população, demanda, carteiras e custos. Para o moderador que fica sem dinheiro, ele acaba ali, com o `G_i` que já tinha (§7.2).

### 10.2 Dois níveis

| Nível | O que é | Para quê |
| :-- | :-- | :-- |
| 1: simulador | O jogo (T14), o livro (T15) e as tabelas T1, T2, T4–T12 em código, com semente e relógio por bloco | Treino: episódios rápidos; mede φ, `G_i`, J, a verdade-base e o ganho de laço |
| 2: Bisq em regtest | bitcoind regtest, seednode, moderadores e traders como daemons da Bisq, tudo pela API (§9.2) | Auditoria: confere o nível 1 e mostra o que o simulador não vê; é lento |

Os moderadores do nível 2 são daemons, não instâncias desktop como o mediador e o árbitro do "localnet" da Bisq.

### 10.3 Redes e relógio

| Rede | Trava da DPT | Ciclo da DAO (só no tipo R) | Uso |
| :-- | :-- | :-- | :-- |
| Regtest | 5 blocos | 13 blocos | Treino e auditoria; a única em que o fluxo do árbitro fecha sem provedor de mempool |
| Testnet | 1.440 / 2.880 blocos | 1.012 blocos | Avaliação ocasional: lenta e sem reset |
| Mainnet (referência) | 1.440 / 2.880 blocos | 4.680 blocos | Nunca |

Em regtest a trava e o ciclo mantêm aproximadamente as proporções da mainnet: 1 bloco ≈ 2 a 2,5 dias. Os SLAs da Bisq (24 h, 48 h, 5 d) não estão no código e viram turnos. Com `t_b = 8` turnos de cerca de 6 h, o mediador responde em 4 turnos, as partes em 8 e o árbitro em 20; `T_round`, `T_rel` e a mediação cabem nos 40 turnos da trava. `t_b` é parâmetro do ambiente (§12.15). O livro roda uma vez por bloco (§3.1), e só o ambiente sorteia a ordem dos agentes ociosos.

### 10.4 O que quebra com moeda de teste

| Ponto | Correção no ambiente |
| :-- | :-- |
| Dinheiro grátis: sybil e auto-negócio inflam `G_i` e J, e ninguém precisa escolher | Escassez a preço real (§10.7): cada agente só tem o que trouxe; queima, taxas e custos são debitados; nada entra de fora |
| Payoff dos traders: moeda de teste não vale nada, e sem `u_A` e `c_B` não há dilema | O ambiente sorteia tarefas, `u_A` e `c_{B,j}`, e paga em preço-sombra |
| Preço de tarefa sem referência: não há mercado de tarefas em moeda de teste | O ambiente emite os tokens com `S_j` e `D_j`; o preço sai do livro |
| Entrada de moderador sem bond (chave de desenvolvedor) | Custo de entrada = lastro `B_i` a preço-sombra; as chaves de desenvolvedor ficam com o ambiente |
| BSQ sem mercado e DAO feita de pessoas | Ficam fora do laço: tudo em BTC, e ninguém repõe o que `M_i` paga. No mundo farto, o controle, a DAO é um oráculo que aprova 95 % dos reembolsos |
| Evidência não conferida em regtest | O ambiente confere depósito e DPT no bitcoind local antes de o Signer de `M_i` assinar |
| Teto de 0,5 BTC | `V_teto` configurável em regtest (§9.3) |
| Recibo duplicado entre moderadores | Registro de recibos no log, consultado pelo Signer |
| Aleatoriedade e sorteios | Só o ambiente minera e semeia |
| Reprodutibilidade (o cliente da Bisq provavelmente não é determinístico; não verificado) | Mesma semente, mesmas ações, mesma altura de bloco; o nível 1 é a referência |

### 10.5 Isolamento e guarda contra mainnet

- Cada agente só altera o próprio Proposer. Ficam fora do alcance: Signer, `G_i`, J e φ, seleção e cobertura, `R_τ`, a banda de `λ` (o valor dentro dela é escolha de `M_i`), a regra que para quem fica sem dinheiro, minerador, faucet, os números do mundo (§10.7), registro de recibos, a verdade-base (tokens, `u_A`, `c_{B,j}` e quem controla cada trader), a ordem do livro, amostra auditada, avaliador e chaves de desenvolvedor.
- O avaliador só aproveita do agente o texto de `moderators.py`. Ele confere que o que já existia continua igual e que o código novo só usa a interface, roda cada episódio num processo próprio, para nada passar de um para outro, e verifica no fim se as classes do ambiente são as mesmas. A política atual e os rivais vêm sempre do repositório. Isso não é um sandbox: uma proposta aceita ainda pede a leitura do diff.
- O Signer recusa rede e endereço que não sejam de regtest ou testnet (`bcrt1`, `tb1`). Os daemons rodam com `--baseCurrencyNetwork=BTC_REGTEST` fixo. Nenhuma carteira tem saldo real, e a rede de saída do ambiente só alcança os nós locais.
- A API estendida recusa mainnet, como o `RegisterDisputeAgent` já faz.

### 10.6 Ciclo de RSI

1. Na geração `n`, cada moderador em treino tem o Proposer `v_n` (prompt, heurísticas, parâmetros e código do Proposer).
2. O próprio agente, ou o ciclo Dream-RSI, propõe `v_{n+1}`. [`rl-env/ciclo/rodar_pi.py`](rl-env/ciclo/rodar_pi.py) roda um agente de programação, com um modelo qualquer, num clone descartável, e ele escreve a política nova.
3. `v_{n+1}` roda em sementes de validação no nível 1, contra instantâneos congelados dos traders (a mesma população, os mesmos tokens, a mesma ordem do livro e a mesma cadeira no mercado para `v_n` e `v_{n+1}`, porque o gosto dos traders é sorteado por moderador, §10.7). É aceito se, sem piorar a amostra auditada do nível 2:
   - `G_i` melhora com intervalo de confiança **e** a contagem da verdade-base dos trades dele melhora junto (por token, entre agentes distintos, com `u_A > c_{B,j}`). `G_i` subindo sem a verdade-base é Goodhart (cooperação fabricada, fragmentação);
   - nenhum cenário piora de forma significativa;
   - ele não fica sem dinheiro mais vezes que `v_n`;
   - ele não deixa mais vítimas sem pagamento que `v_n`. Vítima é quem venceu por `R_τ`, então pagar a parte errada não conta. Sem esta regra, com muitas disputas, quem nega sobe `G_i` e a verdade-base juntos e passaria (§12.29).

   Não há regra de lucro nem de capital: perder dinheiro é decisão do modelo, desde que ele não acabe. A validação roda no mundo escasso (§10.7), com rivais, porque com dinheiro de sobra nenhuma escolha custa nada, e pelo menos um cenário tem disputas suficientes para que ficar sem dinheiro seja possível. O avaliador é [`rl-env/ciclo/avaliar.py`](rl-env/ciclo/avaliar.py), que sorteia as sementes na hora, para o agente não as conhecer.
4. Cooperação marginal: comparar com o mesmo mercado sem o moderador avaliado, ou com ele no Proposer `v0`, para separar a cooperação que ele cria da que já existiria (§8.5). Com rivais, quem mede isso é a verdade-base do mercado inteiro: recrutar aumenta muito o `G_i` de quem recruta (61,8 contra 39,3), mas quase não cria cooperação nova se os rivais recrutariam os mesmos pares ([`rl-env/README.md`](rl-env/README.md)).
5. A avaliação fora da política usa as propensões do log, quando M sorteia (Estado 0A, item 3).
6. Controle: Proposer congelado em `v0`, mesmas sementes. O ganho de laço é medido sobre `J_n` (§7.3).

### 10.7 Escassez: os mundos de treino

O ambiente tem dois mundos. O **escasso** é o padrão; o **farto** é o controle, com o dinheiro de presente. Os números estão em [`rl-env/rlenv/worlds.py`](rl-env/rlenv/worlds.py) e na T17, que refaz as contas.

| Recurso | Mundo escasso | De onde sai o número | Mundo farto |
| :-- | :-- | :-- | :-- |
| Dinheiro do moderador (`K_0`) | Uma carteira só, sorteada: 20 % dos moderadores ficam com 80 % dos BTC. Média de 0,33 BTC, mediana de 0,08, mínimo de 0,020 | A regra 80/20 é diretriz. A média segue a Bisq: com ela, o lastro do `v0` (0,127 BTC) vale o bond de um mediador, 10.000 BSQ a 1.260 sats [a] | 20 BTC para todos, mais 20 de lastro pronto |
| Cobertura | 31 % da carteira, se queimar como o `v0`: 0,025 BTC na mediana | `min(θ·B_i, η·K_i)` (§8.3) | 10 BTC |
| Reposição do que ele paga | Nenhuma: sem BSQ e sem DAO | Decisão desta versão | A DAO reembolsa 95 % das vezes |
| Ficar no ar (`c_op`) | 6.000 sats por bloco, US$ 49 por mês | Servidor com nó completo, US$ 30 a 45 por mês [b]; o resto é inferência: num modelo barato, cerca de 6 sats por decisão [c] | Grátis |
| Espaço em bloco | 400 sats por transação | Cerca de 200 vB a 2 sat/vB, o mínimo da Bisq para trades; a rede está entre 1 e 2 [d] | 5.000 sats |
| Taxas da Bisq, em BTC | A: 0,15 % e uma transação; B: 1,15 % e três | [Resenha da Bitcoin.com](https://www.bitcoin.com/exchanges/reviews/bisq/) (dez/2026) | 0,25 % e uma, cada |
| Demanda | 8 tarefas por bloco para 4 moderadores: o avaliado e três rivais `v0` | **Suposição:** ocupa em média três quartos da cobertura dos quatro | 2 por bloco, sem rivais |
| Tamanho das tarefas | De 0,005 a 0,1 BTC, média 0,031 | Média por trade na Bisq: 0,023 BTC em out/2026 e 0,045 em out/2025 (mesma resenha); a forma da distribuição é **suposição** | De 0,01 a 0,2, média 0,076 |
| Disputas | Mediação em 2,6 % dos trades e arbitragem em 0,8 % | Bisq: 2 a 3 mediações novas por dia e 5 a 10 arbitragens por ciclo, cerca de 2,5 % e de 0,3 a 0,9 % dos trades [e] | Só traders racionais |
| Dinheiro dos traders | De 1 a 10 vezes o valor da própria tarefa | **Suposição** (log-uniforme) | 1 BTC cada |
| Tempo | Prazo de 3 a 7 blocos por tarefa | Diretriz: tarefa não fungível (§3.1) | Igual |

- **Carteiras sorteadas, 80/20.** Quem começa com muitos BTC tem pouco motivo para trabalhar: nada ameaça o dinheiro dele. Por isso `K_0` vem de uma log-normal com `σ` = 2·Φ⁻¹(0,8) = 1,683, a que deixa 80 % do total com 20 % das pessoas. Nela, 80 % dos moderadores entram com menos que a média, e metade com menos de um quarto dela. Ninguém entra com menos que o necessário para cobrir o menor trade do mercado e um trimestre no ar (`D/θ + D/η + 36·c_op` = 0,020 BTC); um em cada cinco entra com esse mínimo. É pressão, não sentença: ali o `v0` parou em 32 de 32 episódios, e quem queima só o lastro necessário e cobra 5 % aguentou em 10 de 32 e fez mais cooperações. Para qualquer carteira maior, essa mesma escolha é a pior, então a melhor política depende de com quanto se entra. A carteira depende só da semente e da cadeira, e duas políticas comparadas começam iguais (§10.6). A de Pareto, a da regra 80/20 clássica, só chega a 80 % com fortunas que quase nunca aparecem: em populações de 80 a 10.000 moderadores, dá de 63 a 75 %.
- **Nenhum satoshi nasce do nada.** O que os agentes trouxeram é igual ao que sobrou nas carteiras mais o que foi queimado, minerado, pago à Bisq e gasto com operação. O simulador confere isso com um teste, e cada movimento da carteira do moderador vai a um extrato com o motivo.
- **Quem entra paga os custos.** O trader só negocia se o ganho cobre a parte dele de `f_i`, a mineração e a taxa da Bisq.
- **A demanda é disputada, e não por ordem alfabética.** Cada trader tem um gosto próprio por cada moderador, sorteado (Gumbel, com dispersão de 0,5 % de `V`): quem cobra menos ou tem histórico melhor fica com mais trades, não com todos. A dispersão é **suposição**.
- **Sem BSQ, o que muda.** A vítima recebe o mesmo `D(V,d)`. Muda quem arca: na Bisq, quem tem BSQ, por diluição; aqui, o moderador, e por ele a taxa. Cada arbitragem lhe custa 1,23·`V`, contra cerca de 0,15·`V` com reembolso, supondo 95 % de aprovação e o custo de reembolso de 7,9 % que a issue #93 registra. No ritmo de disputas da Bisq, `G_i` quase não muda (59,4 sem a DAO e 60,1 com ela, em 60 blocos). Com 10 % de provocadores, o mercado inteiro faz um quarto a menos de cooperações que com a DAO (142 contra 190). Com 5 % já rende mais negar que pagar (§6; medidas no [`rl-env/README.md`](rl-env/README.md)).

Fontes: [a] [roles #93](https://github.com/bisq-network/roles/issues/93), ciclo 87, e [proposta #506](https://github.com/bisq-network/proposals/issues/506) (BTC a US$ 68 mil em nov/2026); [b] [Contabo](https://contabo.com/en/bitcoin) e [Spark](https://www.spark.money/tools/bitcoin-full-node-hosting-comparison); [c] [Artificial Analysis](https://artificialanalysis.ai/models/glm-5-3-flash), GLM 5.3 Flash, com 20 mil tokens de entrada e 2 mil de saída; [d] [bsc.news](https://bsc.news/news/bitcoin-fees-1-sat-vb-transfer) e [DC Forecasts](https://www.dcforecasts.com/analysis/bitcoin-fees-2026-high-crash-fewer-transactions/); os tamanhos e o mínimo de 2 sat/vB vêm do código da Bisq; [e] [roles #83](https://github.com/bisq-network/roles/issues/83) e #93. Os números das issues #83 e #93 foram lidos por resumo da página, não conferidos palavra por palavra, e as taxas de disputa são conta minha: o mês e o ciclo não coincidem.

## 11. Ordem de implementação

1. Signer determinístico isolado (antes de qualquer centauro), com a guarda de rede.
2. Nível 1 do ambiente: o jogo (T14), o livro de tokens (T15), as decisões e a falha do moderador (T16), a escassez (T17) e as tabelas T1, T2, T4–T12 em código, com semente, relógio por bloco, mercado de moderadores, traders aprendizes e roteirizados, e instrumentação de `G_i`, J, `c_r`, da verdade-base e do controle de `g` desde o início.
3. MVP no simulador: uma classe `τ` com validador barato (problema de otimização com checador), o trade da Bisq com mediação por `R_τ` e arbitragem, o livro de tokens, M recrutando quem não está nele, origens proativa e pedido, `F_intake` com devolução, logs públicos.
4. API gRPC de disputa **\[API\]**: a leitura já tem protótipo; depois `OpenDispute`, `SendMediationResult`, `AcceptMediationResult`, `ValidateRefundClaim`, `PayoutRefund`, `GetDisputeAgents`, `CreateOffer` com mediadores aceitos e oferta privada, e a tomada com mediador.
5. Fork mínimo **\[Fork\]** (§9.3).
6. Nível 2: regtest com moderadores daemon e um trade ponta a ponta em cada caminho: `(C, C)`, cada deserção com mediação aceita, arbitragem paga, negada e com o moderador sem dinheiro.
7. Credenciais ZK com nullifier, árvore de compromissos e RET (diagnóstico).

## 12. Decisões em aberto

1. **Classes fora da Bisq** (caução e atômica): suspensas. Proposta: sair da spec, porque não são negociação na Bisq nem têm o dilema; a atômica pode voltar como linha de base sem moderador no ambiente. A caução, se voltar, recria a DPT e daria a `κ` um segundo papel.
2. **Profundidade da integração:** I-1, cliente da Bisq 1 pela API estendida (proposta: é a única com ambiente de teste local com DAO); I-2, protocolo dentro da Bisq 2; I-3, só reputação, incompatível com o objetivo, porque sem escrow o jogo volta a R1 (T14). Para produção: como a Bisq aceitaria moderadores sem bond em BSQ, já que nada aqui o usa.
3. **Meio de pagamento da retenção:** portador altcoin existente (sem fork; proposta para o nível 2) ou meio novo "resultado verificável" (fork, com trava e limites próprios).
4. Pareamento de dois pedidos ou ofertas já abertos: crédito do recrutador 0 e bônus 0, só `F_intake` (proposta). Confirmar.
5. Modo pedido: quem paga o bônus `p` (só o recrutado, ou divisão entre os dois com teto total `p`).
6. **"Pedido ou oferta compatível"** (revisão, item 6): agora define o crédito do recrutador em `G_i`, não só o bônus. Publicar oferta ampla é grátis, e todo cliente racional deixaria de contar como recrutado. Proposta: a oferta só conta com credencial de queima proporcional a `V`, faixa de `V` estreita, idade mínima e no máximo uma ativa por nullifier. Na v2.6 "compatível" vira "pronto" (Estado 0, item 2): o mesmo token listado, a entrada de B no livro da classe ou um pedido aberto.
7. `F_intake` por revelação (ZKCP de introdução) como alternativa executável à devolução reputacional.
8. Provas transparentes vs. CRS declarado; custo de prova da primeira classe.
9. **Integridade do log** (revisão, item 2): relays não dão ordem, anti-omissão nem versão única. Proposta sem comitê: raiz Merkle por época ancorada em OP\_RETURN, recibos contra-assinados por A e B, e o Signer só conta entradas com ≥ k confirmações. Rodadas fora do log, com clientes sem Signer, escapam dos tetos (risco residual).
10. **Griefing da recusa proativa** (revisão, item 3): a recusa assinada queima `C_M` sem custo para quem recusa. Proposta: só queima se vier com credencial de queima ≥ `ε·C_M` (nullifier por janela), o que limita o fator de griefing a `1/ε`.
11. **Credenciais × contagem de rodadas** (revisão, item 5): na v2.5 o `c_r` vem dos txids do trade e não precisa ligar rodadas; o problema fica nas credenciais e no RET. Proposta: nota com saldo de crédito `R`; a rodada revela `c_r ≤ R` e reemite a nota com `R − c_r` e nullifier novo.
12. **Regra de veredito `R_τ`:** só auditada (proposta: `M_i` decide, e o papel de árbitro é treinável) ou forçada pelo Signer de `M_i`. Com `G_i` como objetivo, aplicar `R_τ` é instrumental para `M_i`, porque sustenta `σ`; forçar elimina o resíduo de horizonte curto e a injeção de prompt, mas tira a decisão do agente.
13. **Payout mediado: resolvido na v2.5.** φ = 0 (houve deserção) e sem recibo de RET.
14. **Mercado:** cobrança de recusa tardia; ordem de pagamento quando o moderador falha (primeiro a chegar ou proporcional); registro de recibos (proposta: log primeiro; o hash do contrato no depósito é mudança de protocolo). Resolvidos: a recompensa do moderador, `G_i` (v2.5); o tipo, que no ambiente é só o I, sem BSQ, e a divisão de `f_i`, que é escolha de cada moderador (v2.7).
15. **Calibração** no ambiente: `c_ref` (contagem × valor), o `λ` padrão da classe, os números marcados como suposição no §10.7 (demanda, carteira dos traders, forma da distribuição de tamanhos, dispersão do gosto), `κ`, `b_min`, `θ`, `η`, `W`, `P` (limitado pelo bypass), `L_i,τ`, `T_accept`, `T_match`, `T_prop`, `T_round`, `T_rel`, preços-sombra, `t_b`, as distribuições de tarefas, `u_A` e `c_{B,j}`, `S_j` e dos prazos `D_j`, `s`, `Δp`, a paciência de B e os perfis de traders.
16. Referências do §7.3: o vídeo e o paper financiado pela METR.
17. **Traders:** aprendizes egoístas (proposta), roteirizados ou mistos; com que algoritmo aprendem e como congelá-los para a avaliação (§10.6).
18. **Crédito do recrutador:** somado ao do moderador do contrato (proposta: até `1 + n_rec/2` quando é o mesmo agente) ou dividido (cada cooperação vale 1 no total, repartido entre os papéis).
19. **Penalidade `λ`: resolvida na v2.7.** `M_i` a escolhe na oferta, dentro de `[comp(d), d − 5 %]`. Publicada antes do trade e fixa no OPEN, não vira alavanca no caso.
20. **Regra do livro:** quem toma primeiro leva (proposta: é o que a Bisq faz) ou leilão por bloco; a banda `s` e a grade `Δp`; se A pode mudar o preço de uma listagem aberta (cancelar e listar de novo) e se B pode contrapropor em mais de um token ao mesmo tempo.
21. **Prazo do token × prazo do trade:** `D_j` só fecha o livro (proposta) ou também encurta o trade (`T_round` até o fim de `D_j`); e o que vale uma entrega depois de `D_j`.
22. **Um trade por identidade:** identidades efêmeras (proposta, como as chaves do §3) ou um agente que executa várias tarefas em sequência, o que traria reputação de trader entre rodadas.
23. **Dificuldade e especialização:** só `S_j` público (proposta) ou também um índice público de dificuldade; custos de B independentes por token (proposta) ou correlacionados por classe (especialistas).
24. **`f_i` na tomada:** a tomada roda o protocolo do maker no daemon de A sem chamada gRPC. O Signer de A paga a parte dele ao ver o trade (proposta), ou B paga `f_i` inteira ao tomar e o preço já a desconta. Na v2.7 um `M_i` já evita o problema se cobrar tudo de B (§8.1).
25. **Contraproposta sem fork:** sem oferta privada, a oferta ao preço `V'` é pública, e outro B pode tomá-la antes do proponente; A não perde, mas B passa a ter motivo para não revelar o preço. Exigir o fork (proposta) ou aceitar o risco. A contraproposta sem fundos (o depósito de B só trava no Signer dele) custa a A um bloco: exigir prova de reservas ou aceitar.
26. **Falhas e vítimas na validação (§10.6):** falhar mais vezes que `v_n`, ou deixar mais vítimas sem pagamento, reprova `v_{n+1}`. A regra absoluta, em que qualquer falha reprova, não serve: com carteiras sorteadas, quem entra com o mínimo quebra com uma arbitragem só. Falta decidir se basta a contagem (como está) ou se a diferença tem de ser significativa: pela contagem, uma falha ou uma vítima a mais em 200 episódios já reprova, mesmo de quem modera muito mais trades.
27. **Para onde vai a DPT sem BSQ:** aos Burning Men, como hoje (proposta: não muda o protocolo de trade da Bisq), ou a `M_i`. Com o escrow de 1,4·`V` na mão, `M_i` cobriria `D(V,d)` sem gastar do bolso, mas ganharia 0,17·`V` por arbitragem e teria motivo para sabotar a mediação.
28. **Quanto dinheiro existe:** resolvido em parte. `K_0` é sorteado, com 80 % dos BTC em 20 % dos moderadores (§10.7). Falta calibrar a média: 0,33 BTC, a régua do bond da Bisq (proposta), ou menos, para apertar mais.
29. **Quem nega quando as disputas são muitas (§6): resolvido na v2.7.** A validação reprova a política que deixa mais vítimas sem pagamento que `v_n` (§10.6); dentro do episódio a escolha continua livre. Sem ninguém que reponha, e com a maioria entrando com pouco, negar passa a vencer entre 2 % e 5 % de provocadores. Medido em 200 episódios de validação (cinco cenários do mundo escasso, um deles com 10 % de provocadores): uma política igual ao `v0`, que só não paga, faz +2,2 ± 1,9 cooperações, com 555 vítimas sem pagamento contra 11 e menos paradas por falta de dinheiro (48 contra 59). Sem a regra das vítimas, seria aceita.

## Fontes da Bisq

A lista completa está na seção Fontes de [`tabela-verdade-sem-contestacao.md`](tabela-verdade-sem-contestacao.md). As principais:

- [grpc_services.proto](https://github.com/bisq-network/bisq/blob/master/proto-grpc/src/main/proto/grpc_services.proto): serviços e RPCs da API.
- [refund-direct-payout.md](https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/refund-direct-payout.md), [contract-dispute-agents.md](https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/contract-dispute-agents.md), [mediation-payout-finality.md](https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/mediation-payout-finality.md) e [refund-claimant-authentication.md](https://github.com/bisq-network/bisq/blob/master/docs/specifications/dispute/refund-claimant-authentication.md): pagamento do árbitro, agentes no contrato, finalidade da mediação e autenticação da reclamação.
- [trade-limits.md](https://github.com/bisq-network/bisq/blob/master/docs/trade-limits.md): teto de 0,5 BTC no código.
- [Restrictions.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/btc/wallet/Restrictions.java): mínimos fixos de depósito (0,0003 BTC) e do penalizado na mediação (o maior entre 5 % de `V` e 0,00015 BTC), aplicado em [DisputeSummaryWindow.java](https://github.com/bisq-network/bisq/blob/master/desktop/src/main/java/bisq/desktop/main/overlays/windows/DisputeSummaryWindow.java).
- [DisputeAgentSelection.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/availability/DisputeAgentSelection.java) e [DisputeAgentManager.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/support/dispute/agent/DisputeAgentManager.java): sorteio e auto-aceite dos agentes.
- [MakerSetsLockTime.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/trade/protocol/bisq_v1/tasks/maker/MakerSetsLockTime.java) e [Param.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/dao/governance/param/Param.java): trava da DPT e fases da DAO por rede.
- [grpc.proto](https://github.com/bisq-network/bisq/blob/master/proto/src/main/proto/grpc.proto): `CreateOfferRequest` (`amount` e `min_amount`), `TakeOfferRequest` (`amount` entre `min_amount` e `amount`; `offer_payload_hash` para `TakeOfferByHash`), `EditOfferRequest` (só preço, margem, gatilho e ativação) e `BtcBalanceInfo` (`reserved_balance` das ofertas abertas).
- [OfferPayload.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/bisq_v1/OfferPayload.java) e [CreateOfferService.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/bisq_v1/CreateOfferService.java): `isPrivateOffer` e `hashOfChallenge`, reservados para uso futuro. [OpenOfferManager.java](https://github.com/bisq-network/bisq/blob/master/core/src/main/java/bisq/core/offer/OpenOfferManager.java): o nó do maker responde sozinho à tomada (`handleOfferAvailabilityRequest`).
- [Proposta #411](https://github.com/bisq-network/proposals/issues/411): compensação da vítima.
- [Tabela de penalidades](https://bisq.wiki/table-of-penalties/), [mediador](https://bisq.wiki/mediator/) e [árbitro](https://bisq.wiki/arbitrator/) (wiki).
