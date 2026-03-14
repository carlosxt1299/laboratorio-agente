
import os
import csv
from datetime import datetime
import json
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
import base64
from email.message import EmailMessage

# SCOPES para Calendar y Gmail
SCOPES = [
    'https://www.googleapis.com/auth/calendar.events',
    'https://www.googleapis.com/auth/gmail.send'
]

def get_credentials():
    creds = None
    # Leer client_id y client_secret
    with open('credentials.json', 'r') as f:
        client_data = json.load(f)['installed']
        client_id = client_data['client_id']
        client_secret = client_data['client_secret']

    token_path = 'mcp-google-calendar-token.json'
    if os.path.exists(token_path):
        with open(token_path, 'r') as f:
            token_data = json.load(f)
            token_data['client_id'] = client_id
            token_data['client_secret'] = client_secret
        creds = Credentials.from_authorized_user_info(token_data, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                print(f"Error al refrescar token: {e}")
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
    return creds

def sync_calendar_event(calendar_service, tarea, curso, fecha_entrega):
    try:
        event = {
            'summary': f'[TAREA] {curso}: {tarea}',
            'start': {'dateTime': fecha_entrega.isoformat()},
            'end': {'dateTime': (fecha_entrega.isoformat())},
            'reminders': {
                'useDefault': False,
                'overrides': [
                    {'method': 'email', 'minutes': 60},
                    {'method': 'popup', 'minutes': 60}
                ]
            }
        }
        calendar_service.events().insert(calendarId='primary', body=event).execute()
        print(f"✅ Evento creado para: {tarea}")
    except Exception as e:
        print(f"❌ Error creando evento para {tarea}: {e}")

def send_gmail_alert(gmail_service, tarea, curso, fecha_entrega_str, estado, destinatario):
    try:
        msg = EmailMessage()
        msg.set_content(f"La tarea '{tarea}' del curso '{curso}' venció el {fecha_entrega_str} y su estado es '{estado}'.")
        msg['Subject'] = f"⚠️ ALERTA: Tarea Vencida - {tarea}"
        msg['To'] = destinatario
        encoded_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        create_message = {'raw': encoded_message}
        gmail_service.users().messages().send(userId="me", body=create_message).execute()
        print(f"✅ Alerta enviada para: {tarea}")
    except Exception as e:
        print(f"❌ Error enviando alerta para {tarea}: {e}")

def main():
    creds = get_credentials()
    calendar_service = build('calendar', 'v3', credentials=creds)
    try:
        gmail_service = build('gmail', 'v1', credentials=creds)
        gmail_ready = True
    except Exception as e:
        print(f"⚠️ Gmail no disponible: {e}")
        gmail_ready = False

    hoy = datetime.now()
    destinatario = 'carlosxt1299@gmail.com' # Cambia por tu correo

    with open('data/tareas.csv', 'r', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            tarea = row['Tarea']
            curso = row['Curso']
            fecha_entrega_str = row['Fecha_Entrega']
            estado = row['Estado']
            try:
                fecha_entrega = datetime.strptime(fecha_entrega_str, '%Y-%m-%d %H:%M')
            except Exception as e:
                print(f"❌ Error en formato de fecha para {tarea}: {e}")
                continue

            # Calendario para Pendientes
            if estado == "Pendiente":
                print(f"Sincronizando tarea: {tarea}")
                sync_calendar_event(calendar_service, tarea, curso, fecha_entrega)

            # Alertas Críticas
            if fecha_entrega < hoy and estado != "Entregado":
                print(f"⚠️ Alerta Crítica: {tarea} vencida")
                if gmail_ready:
                    send_gmail_alert(gmail_service, tarea, curso, fecha_entrega_str, estado, destinatario)
                else:
                    print(f"⚠️ Gmail no disponible. No se envió alerta para: {tarea}")

if __name__ == '__main__':
    main()
