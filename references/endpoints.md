# Garmin Connect Personal API — rotas

Fonte: Swagger oficial da Garmin (OpenAPI 3.0.1, "Garmin Connect Personal API" v1.0.0),
https://developer.garmin.com/gc-developer-program/personal/swagger-docs/

- **Base URL:** `https://personal.connectapi.garmin.com` (contas da China: `https://personal.connectapi.garmin.cn`)
- **Todas as rotas são `GET`** (somente leitura) e usam `Authorization: Bearer <access_token>`.
- **Datas:** `YYYY-MM-DD`, no fuso local do usuário.
- **Limites de intervalo:** respeite o máximo de dias indicado em cada rota. Se precisar de mais, divida em blocos.

## Autenticação

| Método | Rota | Header | Observação |
|---|---|---|---|
| POST | `/personalapitoken-service/personal-api/personal-api-key/token` | `Authorization: ApiKey <GARMIN_API_KEY>` | Retorna o access token. Vale 24h ou até a key expirar. Não tem refresh token: é só pedir outro. |

## Activity

| Rota | Parâmetros | O que retorna |
|---|---|---|
| `/activitylist-service/activities/search/activities` | query (todos opcionais): `start` (0), `limit` (99), `favorite` (1/0/-1), `sortOrder` (asc/desc), `sortBy` (padrão `startLocal`; ex.: name, distance, duration), `excludeChildren` (true), `search`, `activityType` (tipo pai, ex.: running, cycling), `activitySubType`, `excludedActivitySubType` (repetível), `eventType` (race, training, recreation, fitness, specialEvent, uncategorized), `startDate`, `endDate`, `minDistance`/`maxDistance` (m), `minDuration`/`maxDuration` (s), `minElapsedDuration`/`maxElapsedDuration` (s), `minElevation`/`maxElevation` (m), `minAvgPower` (W), `upperLatitude`/`lowerLatitude`/`leftLongitude`/`rightLongitude` (bounding box, informe os 4), `lowerMaxDepth`/`upperMaxDepth` (cm), `decoDive`, `minBottomTime`/`maxBottomTime` (s), `requiredField` (repetível) | Busca paginada de atividades. **Ponto de partida para achar `activityId`.** |
| `/activity-service/activity/{activityId}` | path: `activityId` | Resumo, metadados, medições e splits da atividade |
| `/activity-service/activity/{activityId}/workouts` | path: `activityId` | Treinos (workouts) executados na atividade |
| `/activity-service/activity/activityTypes/simple` | nenhum | Todos os tipos de atividade (chaves para `activityType`/`activitySubType`) |
| `/download-service/files/activity/{activityId}` | path: `activityId` | Arquivo original da atividade (ZIP, normalmente com o .FIT) |
| `/wellnessactivity-service/activity/summary/range/{fromDate}/{untilDate}` | path: `fromDate`, `untilDate` (inclusivos) | Resumos de atividades de bem-estar no período |

## Health

| Rota | Parâmetros | O que retorna | Máx. intervalo |
|---|---|---|---|
| `/usersummary-service/usersummary/daily` | query: `calendarDate` | Resumo do dia: passos, calorias, estresse, Body Battery e outros | 1 dia |
| `/usersummary-service/v2/dailysummaries` | query: `startDate`, `endDate` | Resumos diários | 1 ano |
| `/usersummary-service/stats/steps/daily/{startDate}/{endDate}` | path | Passos por dia | 28 dias |
| `/usersummary-service/stats/stress/daily/{startDate}/{endDate}` | path | Estresse por dia | 28 dias |
| `/usersummary-service/stats/hydration/daily/{startDate}/{endDate}` | path | Hidratação por dia | 31 dias |
| `/sleep-service/sleep/dailySleep` | query: `date` | Sono detalhado de uma noite | 1 dia |
| `/sleep-service/sleep/dailySleepSummariesByDate` | query: `startDate`, `endDate` | Resumos de sono | 31 dias |
| `/hrv-service/hrv/{calendarDate}` | path | HRV do dia | 1 dia |
| `/hrv-service/hrv/daily/{fromDate}/{toDate}` | path | Resumos diários de HRV | período |
| `/wellness-service/wellness/dailyHeartRate` | query: `date` | Frequência cardíaca ao longo do dia | 1 dia |
| `/wellness-service/wellness/bodyBattery/reports/daily` | query: `startDate`, `endDate`, `chunks` (opcional: em quantos intervalos dividir o dia; retorna mín./máx. de cada um) | Relatórios diários de Body Battery | 31 dias |
| `/wellness-service/wellness/daily/spo2acclimation/{calendarDate}` | path | Leituras de SpO2 (oximetria) do dia | 1 dia |
| `/metrics-service/metrics/maxmet/daily/{startDate}/{endDate}` | path; query opcional `sport` (lista, ex.: CYCLING, RUNNING; nomes do FIT SDK) | VO2 máx. diário | período |
| `/fitnessage-service/fitnessage/v2/{calendarDate}` | path; query opcional `fullHistoryScan` (se false, olha só os últimos 28 dias) | Idade fitness mais recente até a data | — |
| `/biometric-service/heartRateZones/v2` | query opcional `generateDefaults` | Zonas de frequência cardíaca configuradas | — |
| `/weight-service/weight/all/{startDate}/{endDate}` | path | Todas as pesagens | 364 dias |
| `/weight-service/weight/range/{startDate}/{endDate}` | path; query opcional `includeAll` | Último peso de cada dia, média do período e pesos vizinhos | — |
| `/goal-service/goal/user/effective/weightgoal/{startDate}/{endDate}` | path | Metas de peso vigentes | — |
| `/nutrition-service/food/logs/{date}` | path: `date`; query opcionais: `includeGoals`, `includeNutrition`, `includeMedia` (todos true por padrão), `mealId` | Nutrição do dia: metas, nutrientes e refeições | 1 dia |

## Women's Health

| Rota | Parâmetros | O que retorna |
|---|---|---|
| `/periodichealth-service/menstrualcycle/summary/{calendarDate}` | path | Resumo do ciclo menstrual na data |
| `/periodichealth-service/menstrualcycle/dayview/{calendarDate}` | path; query opcionais: `todayDate`, `reducedResponse`, `skipbm`, `includeAnalysis` | Visão detalhada do dia do ciclo |

## User Profile

| Rota | Parâmetros | O que retorna |
|---|---|---|
| `/userprofile-service/userprofile/settings` | nenhum | Configurações do perfil (unidades, fuso, etc.) |

## Códigos de erro comuns

- `400`: parâmetro faltando ou inválido (ex.: data mal formatada, intervalo acima do máximo)
- `401`: token ausente ou expirado. Gere outro token.
- `403`: sem permissão para o recurso
- `404`: recurso não encontrado (ex.: `activityId` inexistente)
