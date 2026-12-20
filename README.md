# Deskbee Booking Automation

Automação em Python para agendamento programado de estações de trabalho na plataforma Deskbee via API REST, executada no **Google Cloud Run** (`robo-reserva`) e agendada diariamente pelo **Cloud Scheduler** (`despertador-deskbee`), com deploy contínuo a partir da branch `main` via **Cloud Build**.

---

## 📌 Visão Geral

O objetivo deste projeto é automatizar a reserva recorrente de mesas de trabalho na área **Finanças** (2º andar), operando dentro da janela de antecedência máxima permitida pela plataforma (15 dias corridos).

A aplicação realiza autenticação via JWT, varre os próximos 15 dias úteis (fuso `America/Sao_Paulo`), trata colisões de agendamento e implementa estratégia de *fallback* em cascata priorizando a proximidade à estação `EST 2.097`.

---

## 🏗️ Arquitetura e Fluxo de Execução

```
[git push -> main]
        │
        ▼
[Cloud Build Trigger (europe-west1)] ──► Buildpacks (Procfile + requirements.txt)
        │
        ▼
[Cloud Run: robo-reserva (southamerica-east1)]
        ▲
        │ HTTP GET (diariamente às 00:01 America/Sao_Paulo)
[Cloud Scheduler: despertador-deskbee]
        │
        ▼
[POST /api/auth/login] ──► Bearer Token (credenciais via Env / Secret Manager)
        │
        ▼
[Varredura D+1 até D+15 (ignora Sáb/Dom)]
        │
        ▼
[Fallback Finanças: 97 → 90 → 96 → 91 → 95 → 92 → 94 → 93 → 89 → 84 → 88 → 85 → 87 → 86 → 98 → 99 → 100 → 101]
        │
        ├── Status 200/201 ──► Reserva Confirmada (Break)
        ├── Status 412      ──► Já Reservado / Indisponível (log + próxima)
        └── Status 4xx/5xx  ──► Log do erro e continua
```

---

## 🚀 Funcionalidades

- **Autenticação Dinâmica:** Sessão autenticada via `/api/auth/login` gerando token JWT com validação prévia das variáveis de ambiente.
- **Janela Deslizante (Rolling Window):** Cálculo automático de datas no fuso `America/Sao_Paulo` (`zoneinfo`).
- **Filtro de Dias Úteis:** Ignora sábados e domingos.
- **Estratégia de Fallback:** Tenta as 18 estações da baia de **Finanças** (`EST 2.084` a `EST 2.101`) ordenadas por proximidade à `EST 2.097` (e por fim `098` a `101`).
- **Execução Serverless + CD:** Cloud Run (`robo-reserva`) disparado por Cloud Scheduler (`despertador-deskbee`), com deploy automático em push para `main`.
- **Gestão Segura de Credenciais:** Nenhuma credencial fica no código-fonte; `DESKBEE_PASSWORD` é armazenada no **Google Secret Manager**.
- **Fallback Manual no GitHub Actions:** O agendamento (`schedule`) em `.github/workflows/reservar.yml` foi removido para evitar execuções duplicadas com o GCP, mantendo apenas disparo manual (`workflow_dispatch`).

---

## 🛠️ Stack Tecnológica

- **Linguagem:** Python 3.11+
- **HTTP Client:** `requests`
- **Runtime HTTP:** `functions-framework` (`Procfile`: `web: functions-framework --target iniciar_robo`)
- **Cloud:** Google Cloud Run, Cloud Scheduler, Cloud Build (Developer Connect), Secret Manager

---

## ⚙️ Configuração e Execução Local

### 1. Clonar o repositório
```bash
git clone https://github.com/DevBolfarini/automacao_deskbee.git
cd automacao_deskbee
```

### 2. Criar e ativar o ambiente virtual
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar dependências
```bash
pip install -r requirements.txt
```

### 4. Configurar Variáveis de Ambiente
Defina no terminal ou em um arquivo `.env` (ignorado pelo `.gitignore`):

```bash
export DESKBEE_ACCOUNT="sua_organizacao"
export DESKBEE_EMAIL="seu.email@empresa.com"
export DESKBEE_PASSWORD="sua_senha"
```

### 5. Executar
```bash
python main.py
```

---

## ☁️ Produção no GCP

| Recurso | Valor |
| :--- | :--- |
| **Projeto** | `automacoes-507000` |
| **Serviço Cloud Run** | `robo-reserva` (`southamerica-east1`) |
| **Função alvo** | `iniciar_robo` |
| **Cloud Scheduler** | `despertador-deskbee` (`1 0 * * *`, `America/Sao_Paulo`) |
| **Cloud Build Trigger** | `europe-west1` (branch `main` → atualiza `robo-reserva`) |
| **Secrets** | `DESKBEE_PASSWORD` via Secret Manager (`deskbee-password:latest`) |

---

## 📡 Endpoints Mapeados (Referência de API)

### 1. Login
- **Endpoint:** `POST https://api.deskbee.io/api/auth/login`
- **Body:**
  ```json
  {
    "account": "string",
    "email": "string",
    "password": "string",
    "turnstile_token": ""
  }
  ```
- **Response:** `data.access_token` (JWT)

### 2. Reserva (Booking)
- **Endpoint:** `POST https://api.deskbee.io/api/bookings`
- **Header:** `Authorization: Bearer <access_token>`
- **Body:**
  ```json
  {
    "uuid": "string (UUID da mesa)",
    "start_date": "DD/MM/YYYY",
    "start_hour": "09:00",
    "end_date": "DD/MM/YYYY",
    "end_hour": "18:00",
    "reason": "",
    "booking_uuid_identifier": null
  }
  ```
- **Response:** `data.booking_uuid`
