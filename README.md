# IoT Ocupação e Economia de Energia Acadêmica (MVP)

Sistema preditivo de ocupação de salas e otimização energética para ambientes acadêmicos, combinando telemetria de sensores (físicos via ESP32 ou simulados), modelo de classificação treinado no **UCI Occupancy Detection**, backend em **FastAPI** com persistência em **SQLite** e painel interativo em **Streamlit**.

---

## 1. Arquitetura do Sistema

O projeto adota uma arquitetura desacoplada e *offline-first*, pensada para rodar localmente em um notebook (com *hotspot* do celular ou rede local) sem depender de firewalls institucionais ou infraestrutura em nuvem complexa durante apresentações.

```mermaid
flowchart LR
    ESP32[ESP32 + sensores<br/>PIR, DHT22, LDR e atuador] -->|POST /api/leituras| API[FastAPI]
    SIM[Simulador CLI] -->|POST /api/leituras| API
    UI[Emulador no Streamlit] -->|POST /api/leituras| API

    API --> VALID[Validação do payload]
    VALID --> ML[RandomForest<br/>src/ml_pipeline.py<br/>ocupação, probabilidade e ação HVAC]
    ML --> DB[(SQLite<br/>data/processed/telemetry.db)]
    DB --> POLICY[Política do atuador<br/>src/actuator_policy.py]
    POLICY -->|Resposta JSON com relay_on e hvac_mode| ESP32
    POLICY -->|Resposta JSON| UI

    DASH[Dashboard Streamlit] -->|GET /api/historico| API
    API -->|Consulta histórico| DB
    DB -->|Leituras persistidas| API
    API -->|JSON do histórico| DASH
```

O fluxo de ingestão no endpoint é: validação do payload, inferência e regra contextual em `ml_pipeline.py`, gravação da leitura no SQLite e cálculo do comando em `actuator_policy.py`. A API devolve a predição e o comando ao cliente; o firmware do ESP32 aplica `relay_on` ao pino do atuador. O SQLite guarda as leituras e os resultados da inferência; o histórico é entregue ao Streamlit pela rota `/api/historico`, sem acesso direto do painel ao banco.

### Camadas e Responsabilidades

* **Coleta e Simulação (`src/simulator_esp32.py` e `firmware/main.py`):** Envia leituras (`POST /api/leituras`) com temperatura, umidade, luminosidade, $\text{CO}_2$, movimento PIR e indicador de aula agendada. Na bancada física ou no Wokwi, o ESP32 também lê o comando `actuator` (`relay_on` e `hvac_mode`) retornado pela API para acionar o LED ou módulo relé.
* **Ingestão e Decisão (`src/api/main.py`):** Valida o payload com Pydantic, executa a inferência de ocupação, aplica a regra contextual acadêmica (ocupação prevista, aula agendada e temperatura), grava o registro no SQLite e retorna o comando do atuador.
* **Pipeline de Machine Learning (`src/ml_pipeline.py` e `scripts/train_model.py`):** Treina um `RandomForestClassifier` com atributos ambientais e temporais (`hour`, `is_weekend`, `HumidityRatio`) a partir do dataset **UCI Occupancy Detection** (com fallback sintético caso os arquivos ainda não estejam em `data/raw/`).
* **Visualização e Testes (`src/dashboard/app.py` e `tests/test_leituras_api.py`):** Exibe telemetria, estado atual do relé (`relay_on`), modo operacional (`hvac_mode`), histórico de comandos de economia, painel de injeção manual de cenários e suíte automatizada com `pytest`.

---

## 2. Estrutura de Pastas

```text
predictive-iot/
├── data/
│   ├── raw/                        # CSVs / arquivos do UCI Occupancy Detection
│   └── processed/
│       └── telemetry.db            # Banco SQLite local
├── models/
│   └── occupancy_model.joblib      # Modelo treinado salvo
├── scripts/
│   └── train_model.py              # Script de treinamento do modelo
├── firmware/
│   ├── main.py                     # Firmware MicroPython do ESP32
│   └── diagram.json                # Circuito do ESP32 no Wokwi
├── src/
│   ├── __init__.py
│   ├── config.py                   # Caminhos e URL base da API
│   ├── database.py                 # Conexão e consultas SQLite
│   ├── ml_pipeline.py              # Treino, features e predição de ocupação
│   ├── simulator_esp32.py          # Simulador HTTP de telemetria acadêmica
│   ├── api/
│   │   ├── __init__.py
│   │   └── main.py                 # Endpoints FastAPI e lógica do atuador
│   └── dashboard/
│       └── app.py                  # Painel Streamlit e laboratório de cenários
├── tests/
│   ├── __init__.py
│   └── test_leituras_api.py        # Testes automatizados com pytest
└── pyproject.toml                  # Dependências gerenciadas via uv

```

---

## 3. Montagem da Bancada ESP32

A bancada portátil foi projetada para caber em uma caixa organizadora e operar alimentada por cabo USB do notebook ou *power bank*.

### Componentes Recomendados

* **ESP32 DevKit V1** (Wi-Fi integrado).
* **Sensor PIR HC-SR501:** Detecta movimento na sala.
* **Sensor DHT22 (AM2302):** Mede temperatura e umidade relativa.
* **Sensor LDR + resistor de $10\text{ k}\Omega$ (divisor de tensão):** Estima a luminosidade ambiente.
* **LED com resistor ou módulo relé (`GPIO 26`):** Representa o acionamento da carga de climatização/iluminação (`relay_on = True` liga; `relay_on = False` entra em `ECO_OFF`).
* **Protoboard e jumpers.**

### Mapa de Ligação (GPIOs Seguros)

| Componente / Sinal | Pino do Módulo | GPIO no ESP32 | Observação |
| --- | --- | --- | --- |
| **PIR HC-SR501** | `OUT` | `GPIO 27` | Entrada digital (`0` ou `1`); aguarde ~30–60s para estabilização térmica |
| **DHT22** | `DATA` | `GPIO 4` | Barramento digital de dados |
| **LDR** | Nó do divisor (`10kΩ`) | `GPIO 34` | Entrada analógica (`ADC1_CH6`), estável com Wi-Fi ativo |
| **Atuador (LED / Relé)** | `IN` / ânodo | `GPIO 26` | Saída digital controlada pelo campo `actuator.relay_on` da API |

> **Dica de rede no campus:** Conecte o notebook e o ESP32 ao mesmo *hotspot* do smartphone ou rede local sem isolamento de clientes, descubra o IPv4 do notebook com `ipconfig` (PowerShell) e atualize `API_URL` no firmware.

### Simular o ESP32 no Wokwi

Abra a pasta `firmware/` como projeto MicroPython no Wokwi. O arquivo `diagram.json` contém o ESP32, DHT22, PIR, fotoresistor e LED ligados aos GPIOs usados pelo firmware. Em `firmware/main.py`, configure `WIFI_SSID`, `WIFI_PASSWORD` e `API_URL` para a rede e endereço da API acessíveis pelo simulador; `127.0.0.1` aponta para o próprio ESP32 e não para o computador que hospeda a API. Para testar a comunicação com uma API local, a rede do simulador precisa permitir que ele alcance o computador (por exemplo, por meio de um gateway de rede compatível). O LED representa o atuador no GPIO 26.

---

## 4. Configuração e Comandos com `uv`

### Instalar Dependências e Rodar Testes

```powershell
uv sync
uv add --dev pytest
uv run pytest -v

```

### Treinar o Modelo

Coloque os arquivos do **UCI Occupancy Detection** em `data/raw/` (opcional; sem eles, o script usa dados sintéticos equivalentes para teste rápido) e execute:

```powershell
uv run python scripts/train_model.py

```

### Subir a Aplicação (4 Terminais no PowerShell)

1. **API FastAPI:**
```powershell
uv run uvicorn src.api.main:app --reload --host 0.0.0.0 --port 8000

```


2. **Simulador do ESP32 (opcional quando o hardware físico estiver conectado):**
```powershell
uv run python src/simulator_esp32.py --scenario misto --interval 3
uv run python -m src.simulator_esp32 --scenario misto --interval 3
```


3. **Dashboard Streamlit:**
```powershell
uv run streamlit run src/dashboard/app.py

```


4. **Verificação rápida da API:**
```powershell
uv run python -c "import httpx; print(httpx.get('[http://127.0.0.1:8000/health').json](http://127.0.0.1:8000/health').json)())"

```



---

## 5. Roteiro de Demonstração Acadêmica (5 a 7 Minutos)

1. **Contexto e Problema (1 min):** Explique o desperdício energético em salas vazias com climatização ou iluminação ativa e como o cruzamento de sensores com o contexto acadêmico (`scheduled_class`) reduz falsos desligamentos.
2. **Arquitetura e Treinamento (1 min):** Mostre a estrutura modular do repositório, o treino com o dataset **UCI Occupancy Detection** (`scripts/train_model.py`) e os testes automatizados (`uv run pytest -v`).
3. **Cenário 1 — Pico de Calor com Aula Ativa (1,5 min):** Acione **Cenário: Pico de Calor** no painel do Streamlit (ou aqueça/ilumine a bancada com `pir_motion=1` e `scheduled_class=1`). Destaque `predicted_occupancy = 1`, `relay_on = True`, `hvac_mode = ACTIVE_ON` e o LED/relé aceso no ESP32.
4. **Cenário 2 — Aula Cancelada (1 min):** Clique em **Cenário: Aula Cancelada** (`scheduled_class=0`, `pir_motion=0`) para mostrar que uma sala vazia desliga o atuador mesmo com temperatura amena; a temperatura afeta a recomendação de climatização, não o comando de desligamento da carga.
5. **Cenário 3 — Sala Vazia com Desperdício (1,5 min):** Acione **Cenário: Sala Vazia** (`pir_motion=0`, `scheduled_class=0`). Mostre o modelo prevendo sala livre, a transição para `relay_on = False` e `hvac_mode = ECO_OFF`, o apagamento do LED/relé na bancada e o registro no **Histórico de Comandos de Energia e Atuação**.
6. **Encerramento e Evolução (1 min):** Aponte os próximos passos para piloto institucional: integração com grade horária real da instituição, múltiplos nós por bloco e persistência em banco de séries temporais.                                        
