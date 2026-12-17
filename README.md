# Garmin Connect Skill

Skill que dá à sua Bot (Grok Bot, Claude ou outro agente com shell) acesso de **leitura** aos seus dados do Garmin Connect, pela **Garmin Connect Personal API** oficial.

Ela cobre atividades (lista, detalhes e download do .FIT), passos, sono, HRV, frequência cardíaca, Body Battery, estresse, SpO2, VO2 máx., idade fitness, peso, hidratação, nutrição, ciclo menstrual e perfil.

> [!IMPORTANT]
> **Esta skill é somente leitura (read-only).** Ela só **consulta** dados. Ela não cria, edita, apaga nem envia nada para o Garmin Connect ou para o relógio.
>
> A Garmin Connect Personal API só tem rotas `GET`. Por isso a skill **não consegue**:
>
> - criar, editar ou agendar **treinos** (workouts), planos de treino ou calendário
> - enviar treinos ou percursos para o **relógio**
> - criar ou importar **percursos** (courses)
> - enviar atividades ou arquivos **.FIT/GPX**, nem editar, renomear, apagar ou favoritar atividades
> - registrar **peso, comida, hidratação** ou ciclo menstrual
> - alterar **metas**, zonas de frequência cardíaca, perfil ou configurações
>
> "Baixar o .FIT" significa só fazer o download de uma atividade que já existe. Para qualquer coisa que grave dados, use o app Garmin Connect.

```
garmin-connect-skill/
├── SKILL.md                 # instruções que a Bot lê (quando usar, como chamar, regras)
├── references/endpoints.md  # todas as 28 rotas, com parâmetros e limites
└── scripts/garmin.py        # cliente em Python (só stdlib): token, cache e chamadas
```

---

## 1. Gerar a API key na Garmin

1. Entre no **Garmin Connect Web** e abra **https://connect.garmin.com/app/settings/personalApiToken**
2. Clique em **Create Key**
3. Leia e aceite os **Terms and Conditions**
4. Escolha a validade: **30, 90 ou 180 dias, ou 1 ano**
5. Clique em **Create** e **copie a key na hora**. Ela aparece uma única vez. Se perder, apague e gere outra.
6. Clique em **Done**

> A Garmin manda um e-mail mais ou menos uma semana antes de a key vencer. Quando chegar, gere uma nova e troque o secret na Bot (passo 2).

### Como a key vira acesso

A key **não** é usada direto nas rotas. Primeiro ela é trocada por um access token, que vale **24h** (ou até a key vencer). Não existe refresh token: quando o token expira, é só pedir outro. O `scripts/garmin.py` faz isso sozinho e guarda o token em cache.

```bash
# 1) key -> token
curl -X POST 'https://personal.connectapi.garmin.com/personalapitoken-service/personal-api/personal-api-key/token' \
  -H "Authorization: ApiKey $GARMIN_API_KEY"

# 2) token -> dados
curl 'https://personal.connectapi.garmin.com/usersummary-service/usersummary/daily?calendarDate=2026-12-16' \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

Contas da Garmin China usam `personal.connectapi.garmin.cn`. Nesse caso, defina `GARMIN_REGION=cn`.

---

## 2. Colocar a API key na Grok Bot

A skill lê a key da variável de ambiente **`GARMIN_API_KEY`**. Nunca cole a key no chat, num comando de Shell ou num arquivo. A documentação da Grok Bot pede isso explicitamente, porque o que você digita fica no histórico e o modelo vê.

### Opção A: Bot pessoal (cartão de secret seguro)

1. No chat da Bot, peça:
   > Preciso salvar minha Garmin Personal API key como secret com o nome `GARMIN_API_KEY`. Me mostra o campo seguro.
2. A Bot mostra um **cartão de secret** com um campo mascarado. Cole a key **nesse campo**, não na caixa de mensagem.
3. Clique em **Save securely**. O cartão passa a mostrar **Saved** / *Saved securely and kept private*. A partir daí o valor não volta para o chat nem para o modelo.

### Opção B: Team Bot (owners e managers)

1. Abra os detalhes da Bot (clique no nome dela no topo do chat)
2. **Secrets** → **Add secret**
3. Preencha:
   - **Nome (variável de ambiente):** `GARMIN_API_KEY`
   - **Descrição** (a Bot lê a descrição, nunca o valor): `Garmin Connect Personal API key, usada pela skill garmin-connect`
   - **Valor:** a key
4. **Save secret**

> ⚠️ Na Team Bot o secret fica disponível no chat de **todos** os membros do time, ou seja, qualquer um consegue ler **os seus** dados de saúde pela Bot. Para dados pessoais, prefira a opção A.

**Trocar a key quando vencer:** abra o secret → **Replace** → **Replace value**. Secrets só aceitam escrita: não dá para ler o valor antigo.

**Não use o Vault** (Settings → Vault). Ele guarda logins, cartões e contatos para preencher formulários, não API keys.

---

## 3. Instalar a skill na Grok Bot

A Bot tem um computador na nuvem com shell e sistema de arquivos (pasta compartilhada `/workspace`).

1. Envie esta pasta para a Bot (anexe um zip ou faça `git clone` do repositório no computador dela) e peça:
   > Descompacta em `/workspace/garmin-connect-skill`, lê o `SKILL.md` e salva como uma skill chamada **garmin-connect**, mantendo os arquivos de `references/` e `scripts/`.
2. Confira em **Connect apps** (barra lateral) → clique no número de conectados ao lado do título → **Private skills** e ative a skill para essa Bot.
3. Para chamar a skill no chat, digite `@garmin-connect`.

> As skills privadas ficam numa biblioteca única, compartilhada por todas as suas Bots. Para publicar no time: **Connect apps** → número de conectados → abra a skill → **Publish** (a descrição é obrigatória).
>
> A documentação pública da Grok Bot ainda não especifica o formato de arquivo de skill nem um upload direto de pasta. Por isso a instalação acima passa pelo chat. Este `SKILL.md` segue o formato comum (frontmatter `name`/`description` + Markdown), que também funciona no Claude Code e em outros agentes.

---

## 4. Testar

Peça para a Bot rodar:

```bash
test -n "$GARMIN_API_KEY" && echo "secret OK" || echo "secret NÃO encontrado"
python3 scripts/garmin.py token
```

Se aparecer "secret NÃO encontrado", o secret foi salvo com outro nome ou não chega ao shell. Peça à Bot que exporte o secret como `GARMIN_API_KEY` antes de rodar a skill. A doc da Grok Bot não detalha como os secrets aparecem no shell, então vale conferir.

A saída esperada é `{"ok": true, "base_url": "...", "expires_at": "..."}`. Depois, já dá para perguntar em linguagem natural:

- "@garmin-connect como foi meu sono essa semana?"
- "@garmin-connect lista minhas 5 últimas corridas com pace médio"
- "@garmin-connect meu HRV e Body Battery de hoje, estou recuperado pra treinar forte?"
- "@garmin-connect baixa o .FIT da minha última pedalada"

Uso direto do script:

```bash
python3 scripts/garmin.py get /usersummary-service/usersummary/daily calendarDate=2026-12-16
python3 scripts/garmin.py get /activitylist-service/activities/search/activities activityType=running limit=5
python3 scripts/garmin.py get /sleep-service/sleep/dailySleepSummariesByDate startDate=2026-12-10 endDate=2026-12-16
python3 scripts/garmin.py download 1234567890
```

### Erros comuns

| Erro | Causa provável | O que fazer |
|---|---|---|
| `GARMIN_API_KEY não definida` | Secret não salvo ou com outro nome | Refaça o passo 2 com o nome exato |
| `Falha ao obter token (HTTP 401)` | Key vencida, apagada ou digitada errada | Gere uma nova key e troque o secret com **Replace** |
| 401 com conta chinesa | Região errada | Defina `GARMIN_REGION=cn` |
| HTTP 400 | Data fora do formato `YYYY-MM-DD` ou intervalo acima do limite da rota | Veja os limites em `references/endpoints.md` |
| `curl falhou` / erro de SSL | Python muito antigo e sem curl | Instale curl ou um Python 3.10+ |

---

## 5. Bônus: resumo automático todo dia (Routine)

Peça à Bot:

> Cria uma routine que roda todo dia às 7h no meu fuso: usa @garmin-connect pra pegar sono, HRV, Body Battery e o resumo de ontem, e me manda um resumo curto dizendo se hoje é dia de treino forte ou leve.

- Confira o fuso em **Settings → Bot → Timezone**
- A routine só roda no próximo horário agendado. Para rodar agora, use **Test** em *Details* (isso consome uso de verdade).
- Limites: 50 routines por Bot, intervalo mínimo de 5 minutos entre execuções

---

## Limitações

- **Somente leitura.** Não cria, edita nem apaga treinos, percursos, atividades, peso, comida, metas ou configurações (veja o aviso no topo).
- Só dá acesso aos **seus** dados. Para apps com vários usuários, o caminho é o Garmin Connect Developer Program (Business/Enterprise).
- Cada rota tem um intervalo máximo de datas (por exemplo, 28 dias para passos e estresse, 31 para sono e Body Battery, 1 ano para resumos diários).

## Fontes

- Personal API (gerar key e token): https://developer.garmin.com/gc-developer-program/personal/personal-api/
- Personal API FAQ: https://developer.garmin.com/gc-developer-program/personal/personal-faq/
- Swagger oficial das rotas: https://developer.garmin.com/gc-developer-program/personal/swagger-docs/
- Grok Bot: skills, routines e automations: https://docs.grok.com/grok-bot/skills-routines-and-automations
- Grok Bot: segurança e secrets: https://docs.grok.com/grok-bot/approvals-security-and-privacy
