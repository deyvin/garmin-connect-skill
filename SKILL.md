---
name: garmin-connect
description: Busca os dados de saúde e treino do usuário no Garmin Connect pela Personal API oficial da Garmin. Cobre atividades e corridas (lista, detalhes, download .FIT), passos, sono, HRV, frequência cardíaca, Body Battery, estresse, SpO2, VO2 máx., idade fitness, peso, hidratação, nutrição, ciclo menstrual e perfil. Use quando o usuário pedir dados do Garmin, do relógio, de treinos, de sono ou de recuperação, ou um resumo/relatório desses dados.
---

# Garmin Connect (Personal API)

API oficial e **somente leitura** da Garmin para os dados do próprio dono da conta.
A lista completa de rotas e parâmetros está em [references/endpoints.md](references/endpoints.md).

## Requisitos

- Variável de ambiente `GARMIN_API_KEY` com a Personal API key (secret da Bot).
  **Nunca** imprima, registre ou repita a key nem o token na conversa.
- Opcional: `GARMIN_REGION=cn` para contas da Garmin China (padrão `com`).
- Se `GARMIN_API_KEY` não existir, peça ao usuário que a salve como secret (veja o README).
  Não peça que ele cole a key no chat.

## Como chamar

Prefira o script, que pede o token, guarda em cache por 23h e renova sozinho quando recebe 401:

```bash
python3 scripts/garmin.py token                     # valida a key
python3 scripts/garmin.py get <rota> [chave=valor ...]
python3 scripts/garmin.py download <activityId> [saida.zip]
```

Sem Python, use curl:

```bash
BASE=https://personal.connectapi.garmin.com
ACCESS_TOKEN=$(curl -s -X POST "$BASE/personalapitoken-service/personal-api/personal-api-key/token" \
  -H "Authorization: ApiKey $GARMIN_API_KEY" | jq -r '.access_token // .accessToken // .token')
curl -s "$BASE/usersummary-service/usersummary/daily?calendarDate=2026-12-16" \
  -H "Authorization: Bearer $ACCESS_TOKEN"
```

O token vale 24h e não há refresh token: quando expirar, peça outro com a key.

## Receitas

| Pedido do usuário | Chamada |
|---|---|
| "Como foi meu dia ontem?" | `get /usersummary-service/usersummary/daily calendarDate=<ontem>` |
| "Como dormi?" | `get /sleep-service/sleep/dailySleep date=<hoje>` (a noite é registrada na data em que você acorda) |
| "Sono da semana" | `get /sleep-service/sleep/dailySleepSummariesByDate startDate=... endDate=...` |
| "Minhas últimas corridas" | `get /activitylist-service/activities/search/activities activityType=running limit=10` |
| Detalhes de um treino | primeiro a busca acima para pegar o `activityId`, depois `get /activity-service/activity/<id>` |
| Baixar o .FIT | `download <activityId>` (gera um ZIP) |
| "Estou recuperado?" | HRV (`/hrv-service/hrv/<data>`), Body Battery (`/wellness-service/wellness/bodyBattery/reports/daily`), sono e estresse do dia |
| Tendência de VO2 máx. | `get /metrics-service/metrics/maxmet/daily/<ini>/<fim>` |
| Peso | `get /weight-service/weight/range/<ini>/<fim>` |

## Regras

1. Calcule as datas no fuso do usuário. Se ele não disser o fuso, use o de `/userprofile-service/userprofile/settings`.
2. Respeite o máximo de dias de cada rota (ex.: passos e estresse até 28 dias, sono 31, resumos diários 1 ano). Para períodos maiores, divida em blocos.
3. Para listar atividades, pagine com `start`/`limit`. Não peça centenas de uma vez.
4. Resuma as respostas: converta segundos em h:min, metros em km e mostre o pace em min/km. Não despeje o JSON cru.
5. Os dados de saúde são sensíveis. Só envie para fora da conversa (e-mail, planilha, outro app) se o usuário pedir.
6. A skill é **somente leitura**. Se o usuário pedir para criar, editar, agendar ou apagar algo (treino, percurso, atividade, peso, refeição, meta) ou para enviar algo ao relógio, diga que a skill não faz isso e indique o app Garmin Connect. Não tente rotas que não estão em `references/endpoints.md`.
7. Em caso de erro: 401 significa token expirado (gere outro; se persistir, a key venceu ou foi apagada). 400 significa data ou intervalo inválido. 403 ou 404 significam sem acesso ou ID errado.
