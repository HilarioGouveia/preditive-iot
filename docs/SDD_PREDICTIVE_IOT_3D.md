# SDD — Dashboard 3D para Predictive IoT

## 1. Objetivo

Adicionar ao projeto **predictive-iot** uma experiência visual 3D de uma sala de aula inteligente. A cena deve tornar legíveis a ocupação prevista, as leituras dos sensores e o estado recomendado para o HVAC/relé.

O primeiro marco é um demo autônomo, com dados de exemplo e cenários reproduzíveis, publicável como frontend estático na Vercel. A conexão com telemetria real é uma etapa seguinte e opcional.

## 2. Contexto e estado atual

O projeto atual usa:

- **FastAPI** para receber leituras em `POST /api/leituras`, calcular predição e comando do atuador, e servir histórico por `GET /api/historico`.
- **SQLite** para persistir leituras e resultados da inferência localmente.
- **Streamlit** para monitoramento, histórico, emulação de sensores e uma planta da sala em SVG.
- **ESP32** (real ou simulado) como origem de telemetria.

O dashboard 3D será uma interface frontend separada. O primeiro marco não depende do ESP32 nem da disponibilidade da API. O Streamlit, a API, o modelo de ML, o banco local e o firmware permanecem disponíveis e não são substituídos por esta iniciativa.

## 3. Escopo

### Incluído no MVP do demo 3D

- Nova aplicação React, TypeScript e Vite dentro de `frontend/`.
- Cena interativa com React Three Fiber e Drei, representando uma sala de aula inteligente.
- Modo demo com fixtures locais determinísticas para os cenários definidos nesta SDD.
- Indicadores de ocupação, probabilidade, temperatura, umidade, luminosidade, CO₂ estimado, estado do relé e modo HVAC.
- Controles de câmera e seleção de cenário.
- Layout responsivo para desktop e celular.
- Deploy do frontend estático na Vercel, configurando `frontend/` como diretório raiz do projeto Vercel.

### Incluído na etapa de integração com API

- Fonte de dados remota selecionável por `VITE_API_BASE_URL`.
- Consulta somente leitura ao histórico da FastAPI, com atualização periódica.
- Estado visível de conexão, horário da última atualização e mensagens claras de erro.
- CORS limitado à origem de frontend configurada.

### Fora de escopo

- Substituir o Streamlit ou o fluxo de ingestão da FastAPI.
- Treinar ou alterar o modelo de machine learning.
- Enviar comandos do frontend 3D para acionar relés reais.
- Gravar vídeo, áudio ou transmitir vídeo ao vivo.
- Criar agentes de IA ou inferir número real de pessoas a partir da predição binária.
- Tornar o arquivo SQLite local um banco compartilhado para produção na Vercel.

## 4. Arquitetura proposta

```mermaid
flowchart LR
    Browser[React + Vite + React Three Fiber] --> Demo[Fixtures de demonstração]
    Browser -->|GET histórico, polling| API[FastAPI existente]
    API --> ML[Modelo de ocupação]
    API --> DB[(SQLite local ou banco persistente)]
    ESP[ESP32 ou emulador] -->|POST leituras| API
```

### Frontend

- Criar o frontend em `frontend/`, sem mover arquivos atuais de `src/`.
- Usar React, TypeScript, Vite, `three`, `@react-three/fiber`, `@react-three/drei` e `lucide-react`.
- Separar dados de demonstração, cliente HTTP, tipos de telemetria, cena 3D e componentes de interface.
- Não incluir credenciais ou segredos no bundle. Variáveis `VITE_*` ficam públicas no navegador.
- Build de produção: `npm run build`, saída padrão em `frontend/dist`.
- Na Vercel, configurar `frontend/` como Project Root Directory, comando de build `npm run build` e diretório de saída `dist`.

### Backend e integração

- O frontend nunca acessa SQLite diretamente.
- No modo demo, o frontend usa fixtures incluídas no projeto e não precisa de backend público.
- No modo API, consultar `GET /api/historico?limit=1&room_id=<id>` a cada 3 segundos, com um seletor de sala compatível com os IDs aceitos pelo projeto.
- O endpoint de histórico atual retorna leituras persistidas, mas não guarda explicitamente o objeto `actuator` retornado no POST. Para manter a política do backend como fonte de verdade, a API deve enriquecer as respostas de histórico com `relay_on` e `hvac_mode`, recalculando-os com `decide_actuator_command` a partir dos campos persistidos. Se isso não for feito, o frontend deve reproduzir a derivação já usada por `src/dashboard/client.py` e identificar esse valor como derivado.
- Em desenvolvimento com Vite e FastAPI em origens/portas distintas, habilitar CORS apenas para as origens locais necessárias. Em produção, permitir somente o domínio publicado do frontend.
- A integração ao vivo requer que a API esteja hospedada e acessível publicamente. `localhost` no navegador do usuário aponta para o próprio dispositivo, não para o computador do desenvolvedor.
- Se a FastAPI for hospedada em funções serverless, migrar a persistência para um banco durável externo. O SQLite local continua adequado para a execução offline/local atual.

## 5. Modelo de dados do frontend

Mapear os dados existentes sem criar semântica incompatível com a API:

```ts
type RoomTelemetry = {
  timestamp: string;
  room_id: string;
  device_id: string;
  temperature: number;
  humidity: number;
  light: number;
  co2: number;
  pir_motion: 0 | 1;
  scheduled_class: 0 | 1;
  predicted_occupancy: 0 | 1;
  occupancy_probability: number;
  hvac_action: string;
  relay_on: boolean;
  hvac_mode: 'ACTIVE_ON' | 'ECO_OFF';
};
```

`relay_on` e `hvac_mode` podem vir enriquecidos pela API; na ausência deles, derivar pelo mesmo critério de `derive_actuator` no dashboard existente. `occupancy_probability` é um valor de 0 a 1 e deve ser apresentado como percentual.

O demo deve usar o mesmo formato, permitindo que a cena consuma um tipo comum nos modos demo e API.

## 6. Experiência e composição da tela

### Barra superior

- Nome da sala e origem de dados (`Demo` ou `API`).
- Estado da API: demo, online, offline ou leitura desatualizada.
- Horário da leitura apresentada.

### Área 3D

Representar uma sala simples em estilo low-poly, com:

- Piso, paredes, porta, janelas, quadro e carteiras.
- Unidade HVAC, luminárias e pontos visuais para PIR, DHT22, LDR, CO₂ estimado e ESP32.
- Avatares ou silhuetas estudantis visíveis quando `predicted_occupancy === 1`. Isso comunica ocupação prevista, não quantidade observada de pessoas.
- Estados de cor para movimento, temperatura, luminosidade, CO₂ estimado e atuação, acompanhados por texto/legenda para não depender só de cor.
- Presets de câmera **Iso** e **Topo**, mais controles orbitais.

### Painel de métricas

- Ocupação prevista: ocupada/livre e probabilidade.
- Temperatura, umidade, luminosidade e CO₂ estimado.
- Estado do relé, modo HVAC e `hvac_action`.
- Leitura visual somente. O frontend não aciona hardware.

### Cenários demo

Fornecer ao menos estes cenários, coerentes com o emulador atual:

1. **Pico de calor:** temperatura alta, movimento e aula agendada.
2. **Aula normal:** temperatura moderada, movimento e aula agendada.
3. **Aula sem movimento:** aula agendada e PIR sem movimento.
4. **Sala vazia:** sem movimento e sem aula agendada.

A troca do cenário atualiza a cena e os indicadores de modo determinístico, sem enviar POST à API no modo demo.

### Histórico

O modo API pode exibir uma lista simples das leituras recentes. No MVP, não é necessário reproduzir toda a tabela do Streamlit nem adicionar gráficos históricos elaborados.

## 7. Fonte de dados e estados de erro

- O modo demo deve funcionar sem rede e ser o modo padrão quando `VITE_API_BASE_URL` não estiver configurada.
- O modo API só deve ativar quando houver URL configurada ou quando o usuário escolher explicitamente essa fonte.
- Falha da API não deve trocar silenciosamente dados reais por dados fictícios. Mostrar erro, horário da última leitura boa e uma ação de tentar novamente.
- Se não houver leituras para a sala, mostrar estado vazio orientando a usar o emulador ou conectar o ESP32.
- Se os campos `actuator` não existirem em uma resposta histórica, usar a derivação compatível com o dashboard atual e marcar visualmente como derivada, ou aguardar o enriquecimento da API.
- Limitar o polling para uma requisição por ciclo e interromper o timer ao desmontar a tela.

## 8. Roteiro sugerido

### Marco 1 — Demo 3D estático/interativo na Vercel

- Criar a estrutura `frontend/`, tipos, fixtures e layout responsivo.
- Implementar sala 3D, sensores, estado de ocupação/HVAC, presets de câmera e cenários.
- Confirmar que o modo demo funciona sem API e fazer build estático.
- Configurar Vercel para o root `frontend/` e publicar preview antes de produção.

### Marco 2 — Integração local com FastAPI

- Adicionar o cliente HTTP e o modo API por variável de ambiente.
- Enriquecer o histórico com a decisão do atuador ou derivá-la pelo cliente existente.
- Configurar CORS para desenvolvimento e testar com API/emulador local.
- Validar dados ausentes, API offline e seleção de sala.

### Marco 3 — Integração remota opcional

- Hospedar a API em um ambiente com armazenamento durável e acessível ao frontend e aos dispositivos que enviarão leituras.
- Configurar CORS de produção, domínio e variáveis públicas do frontend.
- Não publicar a API local do notebook nem expor SQLite por compartilhamento de pasta.

## 9. Critérios de aceite

- O frontend compila e inicia sem instalar dependências Python no diretório do frontend.
- O modo demo abre sem API e mostra os quatro cenários especificados.
- Cada cenário atualiza ocupação, indicadores, sensores e estado HVAC de forma coerente.
- A cena permite alternar Iso/Topo e orbitar sem perder o layout dos indicadores.
- Em celular, controles e métricas permanecem acessíveis; a cena redimensiona sem cobrir os controles essenciais.
- O modo API consulta a sala selecionada, mostra a hora da última leitura e não mascara falha com dados demo.
- O frontend não envia comandos para GPIO, relé ou HVAC.
- Um build de produção gera `frontend/dist`, pronto para deploy como frontend estático na Vercel.

## 10. Testes recomendados para a implementação

- Testes unitários de mapeamento/derivação de telemetria e cenários demo.
- Testes do estado visual para ocupada/livre, relé ativo/economia e API offline.
- Testes de contrato do cliente HTTP contra respostas de histórico do FastAPI.
- Verificação manual da cena em desktop e viewport mobile.
- Build de produção e preview Vercel antes do deploy público.

## 11. Decisões e restrições

- O MVP da Vercel é um demo visual de leitura, com fixtures locais; não é uma instalação IoT pública.
- A fonte de dados deve ficar explícita na interface para diferenciar demo de telemetria real.
- O app 3D do CanteiroMAS é referência de organização visual e navegação. Modelos, agentes de obra, estado e lógica da construção não são reutilizados no domínio de sala de aula.
- A SDD descreve uma nova aplicação no repositório `predictive-iot`; ela não autoriza remover ou substituir o dashboard Streamlit existente.
