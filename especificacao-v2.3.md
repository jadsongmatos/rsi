# Especificação Técnica v2.3: Câmara de Compensação Cega sobre Bitcoin/Lightning

*Versão 2.3 · consolida a v2.2 e as decisões posteriores · dezembro de 2026*

Marcadores: **\[Núcleo\]** implementável com primitivas existentes; **\[Preliminar\]** exige protótipo e revisão criptográfica; **\[Aberto\]** decisão pendente (§9).

## 0. Mudanças em relação à v2.2

- Sem comitê, DAO, federação, pool ou painel de juízes, consórcio de aleatoriedade ou cerimônia de setup comum. M é proponente **e** juiz, por atestado não custodial (padrão DLC).
- Prêmio de M por origem do recrutamento; qualidade medida por retorno de clientes (RET), não por nota.
- `Tx_Coop_final` adaptada segue removida. Caução reescrita pelo ganho de desvio. J truncado pelo custo externo, com `c_r` também para rodadas atômicas.
- Classes e auditoria sem autoridade; loop gain com definições explícitas e controle.

## 1. Escopo, modelo de confiança e invariantes

Câmara de compensação para **trocas verificáveis** entre humanos, “centauros” (humano+IA) e agentes autônomos, com moderador opcional (M). **Não** se destina à mediação de conflitos confidenciais subjetivos.

- **Custódia Zero-TTP (2-de-2 estrito):** nem M, nem juiz, nem auditor detém chave do escrow. M tem a chave do UTXO de prêmio (§5.2), separado, e uma chave de atestação sem poder de gasto.
- **Julgamento:** classes verificáveis em circuito (ZKCP por HTLC) são atômicas por tranche e não têm juiz. Nas classes com juiz, M atesta o veredito sem custódia e **não vale zero-TTP no julgamento**: quem aceita M como juiz assume o risco, limitado pela queima de M (Estado 4).
- **Sem comitês:** nenhuma autoridade de admissão de classes, pool ou painel de juízes, consórcio de aleatoriedade ou cerimônia de setup comum.
- **Bypass livre:** A e B executam o mesmo contrato sem M (taxas e prêmio zero). M compete por valor, não por exclusividade.
- **Piso de proteção humana por padrão:** Signer determinístico, consentimento acima do limiar e proteção contra coerção valem para todos; declaração voluntária opcional “sou agente”.
- **Logs públicos em commit-reveal com sal:** metadados verificáveis e `H(sal ‖ transcrição)`; conteúdo revelado só em disputa ou auditoria.
- **Premissas (dez/2026):** nenhum covenant ativo no Bitcoin (se algum for ativado, rever prêmio e garantias); PTLC não é pré-requisito; TRUC e âncoras efêmeras na política de relay; relays Nostr independentes.

## 2. Parâmetros, fórmulas e limites

Tipos de classe: **atômica** (pagamento por tranche via ZKCP/HTLC, sem escrow); **com caução** (atômica mais escrow 2-de-2 só de cauções, com fallback estático); **com juiz** (escrow com V retido, tranche única, contestável).

| Parâmetro | Símbolo | Regra |
| :-- | :-- | :-- |
| Classe | `τ`, `Val_{τ,v}` | Endereçada por conteúdo (hash do validador); qualquer um publica. |
| Teto por classe | `V_max,τ` | Calculado do log público: cresce com rodadas e volume lastreados em custo irrecuperável e com o tempo; cai com a taxa de fallback e contestação do hash. Ninguém o concede. |
| Valor e tranches | `V`, `N` | `V ≥ V_min` (custo on-chain); `v_k = V/N`; classes com juiz: `N = 1`. |
| Caução | `C` | `C_A = C_B = C ≥ max(C_min, κ·G/h)`. `G` = maior ganho de desvio: esforço de uma tranche mais atraso (com caução); `max(P, q·V)` (com juiz), com `q` a fração de `V` que um veredito favorável ao contestante deslocaria (estimada nos logs, inicialmente conservadora). `C_min` cobre fallback e âncoras. |
| Haircut | `h ∈ (0,1]` | Fração da caução queimada no fallback e na contestação. Fator de griefing ≈ `1 + D/(h·C)`, com `D` o dano ao outro além da própria queima. |
| Queima de M | `B_M`, `θ ∈ (0,1)` | `B_M`: queima acumulada, verificável on-chain. Com M juiz: `V_r ≤ θ·B_M` e `Σ V` das rodadas abertas sob M `≤ θ·B_M`. |
| Caução proativa | `C_M` | Por destinatário, limitada a fração do capital de M; queimada em recusa assinada. |
| Garantia de M | `R_M` | Autofinanciada; limitada à perda realizada do reclamante e, em agregado, a fração do capital de M. Sem execução on-chain: vale o log público de reclamações honradas e recusadas. |
| Taxas | `F_intake`, `F_up`, `f_judge` | `F_intake`: paga no ingresso, devolvida em REJECT ou sem pareamento em `T_match` (garantia `R_M`). `F_up`: anti-jamming, fixa por classe, nunca escolhida por M. `f_judge`: fixa, antecipada, não reembolsável, igual com ou sem contestação e em todos os resultados. |
| Prêmio | `P`, `p = P/2`, `ρ` | `P`: máximo (proposta autônoma, sucesso, sem contestação). `p`: por lado recrutado. `ρ ∈ (0,1)`: fração fixa do prêmio da origem se houver contestação, independente do veredito. Teto: `P` < valor do que só existe no contrato (§5.4). |
| Roteamento | `f_route` | Taxa atômica se M for hop do pagamento por tranche; total na rodada `≤ (n_rec/2)·P`. Fora disso, bônus voluntário. |
| Prazos | `T_round`, `Δ_conf`, `T_burn`, `T_prize`, `T_prop`, `T_match`, `W` | `T_round(τ,V)` por classe e valor, nunca por perfil. Janela útil `= T_burn − Δ_conf`. `T_prize > T_burn + Δ_conf`. `W`: janela de retorno (§5.3). |
| Constantes | `κ`, `γ` | `κ`: razão máxima entre crédito e custo irrecuperável. `γ`: peso de RET em J. São do protocolo, nunca de M. |

## 3. Chaves, Signer determinístico, credenciais e aleatoriedade

- **Proposer vs. Signer (antes de qualquer centauro).** O LLM só propõe, sobre mensagens tipadas por classe `τ`; texto livre existe só no CONTEST e é dado. A assinatura é de um Signer isolado que nunca decide a partir de texto livre. Ele valida templates de transação, tetos de exposição por rodada e agregado, confirmação humana acima do limiar, **provas ZK de forma determinística**, regra de origem e teto de prêmio (Estado 0), limites do juiz (`V ≤ θ·B_M`, lidos do log público) e a política local de classes aceitas.
- **Transporte.** O resultado cifrado `E` só circula A↔B, ponta a ponta, nunca em relay público nem via M. Hops e M veem a chave `k` ao liquidar, mas sem `E` não decifram.
- **Chaves.** `pk_disc` (opt-in, perfil linkável, isolado do saldo) recebe propostas PROACTIVE; `pk_A`, `pk_B` são efêmeras por rodada. M tem identidade pública persistente: chave de atestação (um nonce por rodada) ancorada em `B_M`, e chave do UTXO de prêmio.
- **Credenciais ZK sem emissor.** Prova de queima on-chain com nullifier. O teto `V ≤ κ·custo` vale por credencial: o nullifier trava a capacidade enquanto a rodada está aberta e a renova depois sem ligar rodadas (estilo e-cash). **\[Preliminar\]** Queimar para um OP\_RETURN com compromisso `c = H(segredo)` e provar pertencimento a uma árvore de compromissos por faixa de valor, reconstruível da cadeia.
- **Provas e aleatoriedade sem comitê.** Preferir provas transparentes (família STARK); um SNARK com CRS exige declarar o CRS como ponto de confiança. Aleatoriedade: hash de um bloco futuro (viés limitado ao custo de descartar um bloco; aceitável com V baixo), sem beacons de consórcio.
- **Livro de ofertas** em relays Nostr compartilhados; reputação portável por credenciais.

## 4. Máquina de estados

### Estado 0: origem do recrutamento

`n_rec ∈ {0,1,2}` é o número de lados que M recrutou por iniciativa própria; a origem define o prêmio máximo e o risco de atenção de M.

| Origem | Lado que veio pronto | `n_rec` | Prêmio máximo de M | `C_M` em risco |
| :-- | :-- | :-- | :-- | :-- |
| Proativa: M inicia sem pedido de ninguém | nenhum | 2 | `P = 2p` | por destinatário |
| Pedido: A pede e M procura B | A | 1 | `p` | só para B |
| M pareia dois pedidos ou ofertas já abertos **\[Aberto 1\]** | A e B | 0 | 0 (só `F_intake`) | nenhum |
| Direto, sem M | A e B | 0 | 0 | n/a |
| Contestada (qualquer origem) | n/a | n/a | `ρ ×` prêmio da origem, fixo e independente do veredito | n/a |

1. **Quem paga:** cada lado recrutado paga o prêmio do próprio recrutamento; quem veio pronto paga zero (já pagou `F_intake`) **\[Aberto 2\]**.
2. **Verificação pelo Signer:** cada lado confere o próprio status (“tinha pedido ou oferta compatível em aberto antes da proposta?”) e recusa prêmio acima de `p`. Compatível = mesma classe `τ` e faixa de `V` sobreposta, publicada ou assinada antes do timestamp da proposta **\[Aberto 3\]**. Quem já tinha pedido ou oferta compatível não conta como recrutado: impede “proposta autônoma” fabricada por front-running do livro.
3. **Sucesso = confirmação positiva** (liquidação cooperativa ou todas as tranches concluídas). Ausência de contestação não basta: M poderia aprender a desencorajá-la.

### Estado 0A: `INTAKE` (pedido)

1. A envia pedido assinado na classe `τ`, com `V ≤ V_max,τ`, e paga `F_intake` via Lightning. A é o lado pronto.
2. M decide `ACCEPT` ou `REJECT`; `REJECT`, ou `ACCEPT` sem pareamento em `T_match`, obriga M a devolver `F_intake`.
3. **Exploração contrafactual:** em casos limítrofes (V capado, perda parcial coberta por M), o convite ou desconto em `f_route` é sorteado com aleatoriedade verificável (§3) e a propensão exata vai ao log, para corrigir o viés de autosseleção do opt-in.

### Estado 0B: `PROACTIVE`

1. M detecta sinergia entre chaves `pk_disc` (opt-in) e trava `C_M` por destinatário.
2. M só é punido por **recusa assinada** dentro de `T_prop`; `C_M` é queimada, não compensada (compensar convidaria fazendas de recusa por pares sybil). Silêncio nunca pune.
3. Aceite mútuo leva a `OPEN`. O prêmio `P` exige que nenhum lado tivesse pedido ou oferta compatível antes.

### Estado 1: `OPEN`

1. M pareia `(A, B)` em relays comuns, com bônus de exploração (estilo DGM/UCB) e teto de liquidez livre.
2. Antes do financiamento publica-se: (a) a regra de divisão padrão determinística e a banda estreita de M (largura menor que o custo de subornar M); (b) nas classes com juiz, o **cardápio finito de resultados**; (c) a **aceitação informada “juiz = M”**: `B_M`, exposição aberta, `f_judge`, custo de contestar (`h`) e estatísticas públicas de veredito (rodadas, % contestadas, distribuição dos resultados).
3. Cada Signer confere origem e prêmio (Estado 0), `V ≤ V_max,τ`, com M juiz `V ≤ θ·B_M` e `Σ V` abertas `≤ θ·B_M`, e a política local de classe.

### Estado 2: `FUNDED`

1. Pagam-se `F_up`, `F_intake` e, nas classes com juiz, `f_judge`.
2. **Classes atômicas (MVP):** sem escrow; segue para `STREAMING`.
3. **Classes com caução e com juiz:** o 2-de-2 (Taproot/MuSig2) guarda as cauções e, com juiz, `V`. Antes de financiar, A e B pré-assinam o **fallback estático** com `nLockTime = T_burn`: devolve `V` (se retido) ao pagador e as cauções descontando o haircut `h` (OP\_RETURN). Com juiz, pré-assinam também a contestação e o UTXO de prêmio **\[Preliminar\]** (§5.2). Saídas usam TRUC com âncoras efêmeras.
4. **Sem `Tx_Coop_final` adaptada:** B conhece o segredo desde o início e poderia completar a assinatura sem entrega; e, com 2-de-2 estrito, A e B sempre podem co-assinar outra transação sem a saída de M.

### Estado 3: `STREAMING` (classes atômicas e com caução)

Para cada tranche `k`:

1. B → A, por canal cifrado A↔B: `(E_k, π_k, h_k)`. `π_k` prova que `Dec(E_k, k)` satisfaz `Val_{τ,v}` e que `SHA-256(k) = h_k`.
2. O Signer de A verifica `π_k` deterministicamente.
3. Só então A trava um HTLC `(h_k, v_k, timeout_k)` para B.
4. B reivindica revelando `k`; A decifra `E_k`.

Riscos assumidos: se A silenciar após o passo 1, B perde o esforço de uma tranche, limitado por `F_up` e pelo tamanho da tranche (o haircut cego não distingue vítima de infrator). Fica fora o risco de especificação (executor otimizando o validador, não a intenção de A). PTLC é otimização futura de privacidade.

### Estado 4: `MEDIATION` e `CONTEST`

1. **Janela útil:** a liquidação confirma on-chain antes de `T_burn − Δ_conf`.
2. **Mediação:** M propõe dentro da banda pré-publicada; as partes assinam ou caem no fallback.
3. **CONTEST: M como juiz não custodial (classes com juiz) \[Preliminar\].**
   - Qualquer lado contesta por ação on-chain explícita que custa o haircut sobre a própria caução (§5.2). A contestação leva o escrow a um DLC: A e B pré-assinam, antes do financiamento, uma liquidação por resultado do cardápio, travada por assinatura adaptadora ao ponto de atestação de M. O veredito se auto-executa, sem co-assinatura de quem perdeu. Todos os estados nascem no início (sem revogação): por isso a tranche é única e `V_min` é alto. Sem atestação até o timeout, vale o fallback com haircut.
   - **Conflito de interesse:** `f_judge` fixa e independente do veredito; custo de contestar fixo no protocolo; prêmio da rodada contestada `= ρ ×` o da origem, qualquer que seja a direção do veredito; razões do veredito em hash, reveladas em auditoria.
   - **Equivocação** (dois resultados com o mesmo nonce) expõe a chave de atestação de M: prova de fraude embutida e fim da reputação. **Veredito errado ou comprado, assinado uma vez, não é punível por ninguém.** A segurança econômica é o custo de corrupção: `V ≤ θ·B_M` e `Σ V` abertas `≤ θ·B_M`.
   - Sem apelação no núcleo. Extensão opt-in para V alto: segunda instância por outro moderador M′.

### Estado 5: `FALLBACK_HAIRCUT`

Expirado `T_burn` sem confirmação cooperativa, qualquer parte transmite o fallback estático: devolve `V` e cauções descontando o haircut. Havendo UTXO de prêmio, o prêmio volta ao pagador (§5.2).

## 5. Prêmio de M, retorno de clientes e teto do bypass

### 5.1 Regra e escala

O prêmio máximo só existe quando M inicia de forma autônoma e a rodada termina com sucesso sem contestação (Estado 0). Um lado já pronto reduz o teto à metade; contestação por qualquer parte reduz o prêmio a `ρ ×` o da origem, fixo e independente do veredito. Escala: proativa `P` > pedido `p` > contestada `ρ·prêmio` > 0 (direto e pareamento de prontos). `f_judge` é à parte.

### 5.2 Pagamento do prêmio

**\[Núcleo\] Classes atômicas e com caução:** não há como prender um prêmio contingente. Cobra-se (i) `F_intake` antecipada, pequena, devolvida se não houver pareamento em `T_match`; e (ii) se M for o hop do pagamento por tranche, `f_route` atômica, com total `≤ (n_rec/2)·P`. A diferença entre máximo e reduzido vive em J e em RET.

**\[Preliminar\] Classes com juiz:** UTXO de prêmio separado, financiado no FUNDED pelo(s) lado(s) recrutado(s); M tem a chave só desse UTXO. Invariantes:

1. Sem ação on-chain de A ou B antes de `T_prize`, M reivindica o prêmio inteiro em `T_prize` (CLTV).
2. A contestação é uma transação pré-assinada antes do financiamento, uma por parte, travada por assinatura adaptadora a um segredo do próprio contestante, para que ninguém queime a caução do outro contestando em seu nome. Ela queima `h·C` do contestante, paga `ρ ×` prêmio a M, devolve o restante ao pagador e leva o escrow ao DLC do veredito.
3. Fallback em dois níveis: F1 (válido desde `T_burn`) gasta escrow e prêmio e devolve o prêmio ao pagador; F2 (válido após `T_prize`) gasta só o escrow, caso M já tenha reivindicado.
4. `T_prize > T_burn + Δ_conf`.
5. O fechamento cooperativo gasta só o escrow, e o prêmio fica com M. Limite conhecido: o cancelamento consensual também paga M **\[Aberto 4\]**.
6. Calibração: `h·C ≥ κ·max(P, q·V)`, para que contestar nunca seja saída barata do prêmio nem arma barata contra M.
7. Todas as pré-assinaturas são trocadas antes de transmitir a transação de financiamento.

**Plano B:** se a construção não passar na revisão, o prêmio vira bônus voluntário e a escala de 5.1 vive só em J, RET e no log público de bônus pagos.

### 5.3 Retorno de clientes (RET) em vez de nota

Voltar é preferência revelada: custa dinheiro. Para virar sinal confiável:

- Conta só quem **inicia** a volta, com um novo pedido a M. Aceitar proposta proativa é M escolhendo quem já gosta dele.
- Conta clientes distintos por nullifier, cada um com credencial de queima mínima e crédito acumulado `≤ κ·B`. Prova ZK de que a credencial tem um recibo de M de rodada COOP, com nullifier por janela `W`; a prova não liga rodadas.
- Conta a preço cheio. Retorno comprado por desconto ou rebate não conta (ou entra proporcional ao preço pago).
- Conta a pessoa, não o par. O par que segue direto depois de casar é o matching funcionando, não churn; o retorno do par por M mede juiz e garantia.
- O sinal chega depois de `W`: usar rodadas mais velhas que `W` ou estimador com censura.
- RET não vê dano que o cliente não percebe (executor otimizando o validador) nem externalidades; fallback e contestação permanecem em J. Mede satisfação e dependência juntas; bypass, livro compartilhado e credenciais portáveis mantêm a saída barata.

### 5.4 O bypass limita o prêmio

O prêmio só é cobrável dentro do contrato de M, e quem recebeu a introdução pode contratar direto. Logo `P` deve ficar abaixo do valor do que só existe dentro do contrato: juiz com `B_M`, garantia `R_M` e desconto de caução por credencial. Acima disso, os clientes vão ao bypass, RET cai e J penaliza M.

## 6. Contramedidas anti-sybil, anti-cartel e sem autoridade

- **Custo irrecuperável real:** só contam queima e taxa de mineração. Taxas pagas a M voltam a M em auto-negociação. Heurísticas de cluster de UTXO são sinal auxiliar, nunca segurança (CoinJoin as derrota).
- **Classes sem autoridade:** classe = hash do validador; `V_max,τ` sai do log público (§2). “Auditoria” é atestação assinada por qualquer auditor, ponderada pela queima dele, e cada Signer escolhe quais contam. Ninguém admite ou veta classes.
- **Externalidades:** sem autoridade, restringi-las é política local do cliente, não garantia do protocolo. O conluio A+B contra terceiros só é contido pelo que a classe consegue codificar (mundo fechado). Não há termo de externalidade em J.
- **M proponente e juiz:** limites mecânicos do Estado 4 e aceitação informada. A banda limita o ganho máximo de um suborno à sua largura.
- **“Autônomo” não gameável:** a regra de origem (Estado 0) é verificada pelo Signer de cada lado.
- **Sem comitês escondidos:** sem beacon de consórcio (hash de bloco), sem cerimônia comum (provas transparentes ou CRS declarado), sem indexador privilegiado (a árvore de compromissos é reconstruível da cadeia).
- **Garantias autofinanciadas** (`R_M`, devolução de `F_intake`) não têm execução on-chain: a credibilidade é o histórico público de reclamações honradas e recusadas.

## 7. Economia, objetivo de aprendizado e loop gain

### 7.1 Objetivo

`J = Σ_r (n_rec(r)/2) · w(c_r) · min(V_r, κ·c_r) · φ_r  +  γ · Σ_u w(c_u) · RET_u`

- `φ_r = 1` (COOP sem contestação), `ρ` (concluída após contestação), `0` (fallback). `w` é saturante em `[0,1]` e nunca cresce com taxas cobradas por M. Todas as constantes são do protocolo.
- `c_r`: custo irrecuperável externo da rodada. Rodadas com txid: queima e taxa de mineração. **Rodadas atômicas:** `c_r = Σ_s B_s / n_s(época)`, com `B_s` a queima da credencial do lado `s` e `n_s` o número de rodadas em que ela participou na época; cada unidade de queima é creditada uma só vez.
- `RET_u = 1` se o cliente `u` (nullifier por janela `W`) iniciou um novo pedido a M, a preço cheio, depois de uma rodada COOP.
- “Excedente” não é observável no log; `min(V_r, κ·c_r)` é o proxy, truncado para que auto-negócio grande e barato não infle J.
- Ancoragem do proxy: comparar periodicamente J com uma amostra auditada. Se J sobe e a amostra não, o proxy descolou.

### 7.2 Risco de ruína

`C_M`, `R_M` e `Σ V` sob M como juiz são frações do capital e da queima de M, em agregado: um bug de template quebra muitas rodadas de uma vez.

### 7.3 Loop gain (medição empírica, não tabelada)

- Ganho absoluto `a_n = J_{n+1} − J_n`; relativo `r_n = a_n/J_n`. `g_abs = a_{n+1}/a_n`; `g_rel = r_{n+1}/r_n`. `g_abs` persistentemente `< 1` satura; `g_abs = 1` é linear; `g_rel = 1` é ganho relativo constante (exponencial); `g_rel > 1` vai além. No guindaste, cada bloco soma 1 (`g_abs = 1`) e `g_rel = N/(N+1)`.
- Medir com controle: o mesmo ciclo de Dream-RSI com o proponente de políticas congelado em v0 vs. evolutivo, sobre os mesmos logs, com intervalo de confiança. Hipótese nula: `g ≪ 1` (o Dream-RSI melhora a heurística de busca, não o modelo; o feedback não fica mais forte).
- Referências a completar: o vídeo que usa o enquadramento (título, canal, data) e o paper financiado pela METR, separadamente. O 0,6 do vídeo é derivação própria da apresentadora a partir de uma estimativa autodeclarada (que, segundo o vídeo, a Anthropic reconhece superestimar), não um número oficial da METR.
- Teto prático: verificabilidade, fallback e Myerson–Satterthwaite.

## 8. Ordem de implementação

1. Signer determinístico isolado (antes de qualquer centauro).
2. MVP sem escrow: uma classe `τ` com verificador barato em circuito (problema de otimização com checador), ZKCP por HTLC, M só no matching, origens proativa e pedido, `F_intake` com devolução, logs públicos.
3. Instrumentação de J, RET, `c_r` e do controle de `g` desde o MVP.
4. Escrow estático com haircut (fórmula de `C`, TRUC e âncoras).
5. Classes com juiz (DLC) com limites `θ·B_M`.
6. Prêmio contingente (UTXO e contestação), só após protótipo e revisão.
7. Credenciais ZK com nullifier, árvore de compromissos e RET.

## 9. Decisões em aberto

1. Prêmio quando M pareia dois pedidos ou ofertas já abertos: proposta 0 (só `F_intake`). Confirmar.
2. Modo pedido: quem paga `p` (só o recrutado, ou divisão entre os dois com teto total `p`).
3. Definição operacional de “pedido ou oferta compatível”.
4. Prêmio contingente: versões da transação de contestação por parte (e os dois conjuntos de CETs resultantes), nonces MuSig2, taxas TRUC e o cancelamento consensual, que hoje paga M.
5. `F_intake` por revelação (ZKCP de introdução) como alternativa executável à devolução reputacional.
6. Provas transparentes vs. CRS declarado; custo de prova da primeira classe.
7. Segunda instância opt-in (M′) para V alto.
8. Calibração empírica de `ρ`, `κ`, `θ`, `h`, `q`, `γ`, `W` e `P` (este limitado pelo bypass).
