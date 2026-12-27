import os
import requests
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Tenta carregar o .env para testes locais no seu PC
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # No Cloud Run, ignora se não tiver python-dotenv instalado

# URLs da API
URL_LOGIN = "https://api.deskbee.io/api/auth/login"
URL_BOOKINGS = "https://api.deskbee.io/api/bookings"
REQUEST_TIMEOUT_SECONDS = 30
TIMEZONE = ZoneInfo("America/Sao_Paulo")

# Lê exclusivamente das variáveis de ambiente (Cloud Run / Secret Manager ou .env local)
ACCOUNT = os.getenv("DESKBEE_ACCOUNT")
EMAIL = os.getenv("DESKBEE_EMAIL")
PASSWORD = os.getenv("DESKBEE_PASSWORD")

# Lista de mesas na ordem de prioridade (Fallback) — Área de Finanças (proximidade à EST 2.097, depois 098–101)
MESAS_PRIORIDADE = [
    {"nome": "EST 2.097", "uuid": "e56e66dc-523f-4076-9df7-57cf95b26e36"},
    {"nome": "EST 2.090", "uuid": "b15a85c3-240d-42e2-a150-b23268ee3fca"},
    {"nome": "EST 2.096", "uuid": "565a041c-b803-457c-880e-76bc98ba0d4b"},
    {"nome": "EST 2.091", "uuid": "5c9e583e-003b-4283-8285-5042c90449a3"},
    {"nome": "EST 2.095", "uuid": "fe9f1df1-709c-4b5d-9498-c53cc5722353"},
    {"nome": "EST 2.092", "uuid": "2ab168e5-7b2d-4966-8a67-c9fbe50f88f5"},
    {"nome": "EST 2.094", "uuid": "79d55ea1-63f1-4001-b26b-44173a8abf90"},
    {"nome": "EST 2.093", "uuid": "087d6895-57b3-49b2-b87f-4598daa4f82f"},
    {"nome": "EST 2.089", "uuid": "432845cb-30be-432b-bd47-811fb32f04a0"},
    {"nome": "EST 2.084", "uuid": "b4a26301-0aee-474c-b279-230f0a7fd2bb"},
    {"nome": "EST 2.088", "uuid": "79565c82-1723-41cc-ac67-c283e4c3ed5b"},
    {"nome": "EST 2.085", "uuid": "a9cef985-0958-49eb-9818-1b5aa564110f"},
    {"nome": "EST 2.087", "uuid": "2a246157-f989-430e-afcb-fb82d5a80ec1"},
    {"nome": "EST 2.086", "uuid": "9769a94b-38ff-4485-ac1a-41eea4d68e9a"},
    {"nome": "EST 2.098", "uuid": "e0396c3e-5de6-4147-96de-585161577c9d"},
    {"nome": "EST 2.099", "uuid": "ec89c824-dfdc-4269-be8d-218f229be840"},
    {"nome": "EST 2.100", "uuid": "224b0668-482d-4c49-97de-e8b119f6c454"},
    {"nome": "EST 2.101", "uuid": "4a433d35-b0c7-4b10-8921-98f751328a81"},
]

HORA_INICIO = "09:00"
HORA_FIM = "18:00"


def fazer_login(email, password, account):
    payload = {
        "account": account,
        "email": email,
        "password": password,
        "turnstile_token": ""
    }

    print(f"[*] Fazendo login para: {email}...")
    resposta = requests.post(URL_LOGIN, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)

    if resposta.status_code == 200:
        dados = resposta.json()
        token = dados.get("data", {}).get("access_token")
        print("[+] Login realizado com sucesso!")
        return token
    else:
        print(f"[-] Erro no login. Código: {resposta.status_code}")
        print("Detalhes:", resposta.text[:300])
        return None


def calcular_data_alvo(dias_a_frente=15):
    """
    Calcula a data exata de daqui a N dias no fuso America/Sao_Paulo e formata para 'DD/MM/YYYY'.
    """
    data_alvo = datetime.now(TIMEZONE) + timedelta(days=dias_a_frente)
    data_formatada = data_alvo.strftime("%d/%m/%Y")
    dia_semana = data_alvo.weekday()
    nomes_dias = ["Segunda-feira", "Terça-feira", "Quarta-feira", "Quinta-feira", "Sexta-feira", "Sábado", "Domingo"]

    print(f"[*] Data calculada ({dias_a_frente} dias à frente): {data_formatada} ({nomes_dias[dia_semana]})")
    return data_formatada, dia_semana


def agendar_mesa(token, mesa_uuid, data_str, hora_inicio, hora_fim):
    """
    Dispara o POST para criar a reserva da mesa usando o Bearer Token.
    """
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }

    payload = {
        "uuid": mesa_uuid,
        "start_date": data_str,
        "start_hour": hora_inicio,
        "end_date": data_str,
        "end_hour": hora_fim,
        "reason": "",
        "booking_uuid_identifier": None
    }

    return requests.post(URL_BOOKINGS, headers=headers, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)


def extrair_mensagem_erro(resposta):
    """
    Decodifica o JSON da resposta para converter escapes Unicode (ex.: '\\u00ea' -> 'ê').
    Se o corpo não for JSON válido, retorna o texto bruto truncado.
    """
    try:
        dados = resposta.json()
        if isinstance(dados, dict) and dados.get("message"):
            return str(dados["message"])
    except ValueError:
        pass
    return resposta.text[:300]


def iniciar_robo(request=None):
    """
    Função principal chamada pelo Google Cloud Run (via trigger HTTP do Cloud Scheduler)
    ou localmente/manualmente se executado no terminal.
    """
    print("Iniciando execução do robô de reservas...")

    faltando = [
        nome for nome, valor in [
            ("DESKBEE_ACCOUNT", ACCOUNT),
            ("DESKBEE_EMAIL", EMAIL),
            ("DESKBEE_PASSWORD", PASSWORD),
        ] if not valor
    ]
    if faltando:
        msg = f"Variáveis de ambiente ausentes: {', '.join(faltando)}"
        print(f"[-] {msg}")
        return msg, 500

    token = fazer_login(EMAIL, PASSWORD, ACCOUNT)
    if not token:
        return "Erro ao autenticar na API do Deskbee.", 500

    print("\n" + "=" * 50)
    print("🔍 INICIANDO VARREDURA DOS PRÓXIMOS 15 DIAS")
    print("=" * 50)

    # Varre de D+15 até D+1: prioriza o dia recém-aberto (mais disputado) logo após o login
    for dias in range(15, 0, -1):
        data_reserva, dia_semana = calcular_data_alvo(dias_a_frente=dias)

        # Pula sábados (5) e domingos (6)
        if dia_semana in [5, 6]:
            print(f"⏩ Pulando {data_reserva}: Fim de semana.\n")
            continue

        reserva_feita = False
        ja_reservado = False
        for mesa in MESAS_PRIORIDADE:
            print(f"[*] Tentando {mesa['nome']} para o dia {data_reserva}...")
            resposta = agendar_mesa(token, mesa["uuid"], data_reserva, HORA_INICIO, HORA_FIM)

            if resposta.status_code in [200, 201]:
                dados = resposta.json()
                booking_uuid = dados.get("data", {}).get("booking_uuid")
                print(f"[🎉] SUCESSO! {mesa['nome']} reservada para {data_reserva}!")
                print(f"[+] ID da Reserva: {booking_uuid}\n")
                reserva_feita = True
                break
            else:
                mensagem_erro = extrair_mensagem_erro(resposta)
                mensagem_lower = mensagem_erro.lower()
                print(f"[-] Não foi possível reservar {mesa['nome']}. (Status {resposta.status_code}) - {mensagem_erro[:300]}")
                # Diferencia "você já possui reserva" (para o dia) de "mesa já possui reserva" (tenta próxima)
                if "você já possui" in mensagem_lower or "you already have" in mensagem_lower:
                    print(f"[i] Você já tem reserva para o dia {data_reserva}.\n")
                    ja_reservado = True
                    break

        if not reserva_feita and not ja_reservado:
            print(f"[-] Nenhuma mesa prioritária disponível para {data_reserva}.\n")

    print("=" * 50)
    print("🏁 VARREDURA CONCLUÍDA COM SUCESSO!")
    print("=" * 50)

    return "Execução finalizada com sucesso!", 200


if __name__ == "__main__":
    iniciar_robo()
