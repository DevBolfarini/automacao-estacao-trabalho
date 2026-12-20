# 📘 Guia de Desenvolvimento: Automação Deskbee

Este documento reúne as regras de negócio, a ordem atual de preferência das mesas e o mapeamento da API do Deskbee.

---

## 🎯 Regras de Negócio e Arquitetura

1. **Ciclo de Autenticação (Token):**
   - `DESKBEE_ACCOUNT`, `DESKBEE_EMAIL` e `DESKBEE_PASSWORD` vêm do ambiente (`DESKBEE_PASSWORD` via Secret Manager em produção).
   - O login é feito **uma única vez** por execução para obter o `access_token` (JWT).
   - Todas as chamadas seguintes usam apenas `Authorization: Bearer <access_token>`.
2. **Cálculo da Data Alvo (Janela de 15 dias):**
   - Varre de `D+1` até `D+15` no fuso `America/Sao_Paulo`.
   - Considera apenas dias úteis (segunda a sexta).
3. **Lista de Preferência de Mesas — Área de Finanças (2º Andar):**
   Ordem por proximidade à `EST 2.097`, seguida de `098` a `101`:

   | Ordem | Mesa | UUID |
   | :---: | :--- | :--- |
   | 1 | `EST 2.097` | `e56e66dc-523f-4076-9df7-57cf95b26e36` |
   | 2 | `EST 2.090` | `b15a85c3-240d-42e2-a150-b23268ee3fca` |
   | 3 | `EST 2.096` | `565a041c-b803-457c-880e-76bc98ba0d4b` |
   | 4 | `EST 2.091` | `5c9e583e-003b-4283-8285-5042c90449a3` |
   | 5 | `EST 2.095` | `fe9f1df1-709c-4b5d-9498-c53cc5722353` |
   | 6 | `EST 2.092` | `2ab168e5-7b2d-4966-8a67-c9fbe50f88f5` |
   | 7 | `EST 2.094` | `79d55ea1-63f1-4001-b26b-44173a8abf90` |
   | 8 | `EST 2.093` | `087d6895-57b3-49b2-b87f-4598daa4f82f` |
   | 9 | `EST 2.089` | `432845cb-30be-432b-bd47-811fb32f04a0` |
   | 10 | `EST 2.084` | `b4a26301-0aee-474c-b279-230f0a7fd2bb` |
   | 11 | `EST 2.088` | `79565c82-1723-41cc-ac67-c283e4c3ed5b` |
   | 12 | `EST 2.085` | `a9cef985-0958-49eb-9818-1b5aa564110f` |
   | 13 | `EST 2.087` | `2a246157-f989-430e-afcb-fb82d5a80ec1` |
   | 14 | `EST 2.086` | `9769a94b-38ff-4485-ac1a-41eea4d68e9a` |
   | 15 | `EST 2.098` | `e0396c3e-5de6-4147-96de-585161577c9d` |
   | 16 | `EST 2.099` | `ec89c824-dfdc-4269-be8d-218f229be840` |
   | 17 | `EST 2.100` | `224b0668-482d-4c49-97de-e8b119f6c454` |
   | 18 | `EST 2.101` | `4a433d35-b0c7-4b10-8921-98f751328a81` |

4. **Agendamento e Deploy:**
   - Execução diária às `00:01` (`America/Sao_Paulo`) via Cloud Scheduler (`despertador-deskbee`) → Cloud Run (`robo-reserva`).
   - Deploy automático a cada `git push` na branch `main` via Cloud Build trigger (`europe-west1`).
   - O workflow em `.github/workflows/reservar.yml` mantém apenas disparo manual (`workflow_dispatch`).

---

## 📌 1. Mapeamento das Requisições HTTP

### 1.1. Login (Autenticação)
* **Endpoint:** `POST https://api.deskbee.io/api/auth/login`
* **Payload:**
  ```json
  {
    "account": "sua_conta",
    "email": "seu_email",
    "password": "sua_senha",
    "turnstile_token": ""
  }
  ```
* **Retorno:** `data.access_token`.

### 1.2. Agendamento de Mesa (Booking)
* **Endpoint:** `POST https://api.deskbee.io/api/bookings`
* **Headers:**
  * `Authorization: Bearer <SEU_ACCESS_TOKEN>`
  * `Content-Type: application/json`
* **Payload:**
  ```json
  {
    "uuid": "<UUID_DA_MESA>",
    "start_date": "DD/MM/YYYY",
    "start_hour": "09:00",
    "end_date": "DD/MM/YYYY",
    "end_hour": "18:00",
    "reason": "",
    "booking_uuid_identifier": null
  }
  ```
* **Retorno esperado:** `data.booking_uuid`.

### 1.3. Consulta de Estações do 2º Andar
* **Endpoint:** `GET https://api.deskbee.io/api/plant/e079f8f4-9c6c-42ee-9709-947fff8186d4/places`
* **Headers:** `Authorization: Bearer <SEU_ACCESS_TOKEN>`
