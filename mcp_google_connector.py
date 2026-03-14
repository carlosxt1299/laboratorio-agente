
import os
import json
import base64
from datetime import datetime
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from email.message import EmailMessage

SCOPES = [
    'https://www.googleapis.com/auth/calendar.events',
    'https://www.googleapis.com/auth/gmail.send'
]

class MCPGoogleConnector:
    def __init__(self, credentials_path='credentials.json', token_path='mcp-google-calendar-token.json'):
        self.credentials_path = credentials_path
        self.token_path = token_path
        self.creds = self.get_credentials()
        self.calendar_service = build('calendar', 'v3', credentials=self.creds)
        try:
            self.gmail_service = build('gmail', 'v1', credentials=self.creds)
            self.gmail_ready = True
        except Exception as e:
            print(f"⚠️ Gmail no disponible: {e}")
            self.gmail_ready = False

    def get_credentials(self):
        creds = None
        with open(self.credentials_path, 'r') as f:
            client_data = json.load(f)['installed']
            client_id = client_data['client_id']
            client_secret = client_data['client_secret']
        if os.path.exists(self.token_path):
            with open(self.token_path, 'r') as f:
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
                flow = InstalledAppFlow.from_client_secrets_file(self.credentials_path, SCOPES)
                creds = flow.run_local_server(port=0)
            with open(self.token_path, 'w') as token:
                token.write(creds.to_json())
        return creds

    def sync_calendar_event(self, tarea, curso, fecha_entrega):
        try:
            event = {
                'summary': f'[TAREA] {curso}: {tarea}',
                'start': {
                    'dateTime': fecha_entrega.isoformat(),
                    'timeZone': 'America/Mexico_City'
                },
                'end': {
                    'dateTime': fecha_entrega.isoformat(),
                    'timeZone': 'America/Mexico_City'
                },
                'reminders': {
                    'useDefault': False,
                    'overrides': [
                        {'method': 'email', 'minutes': 60},
                        {'method': 'popup', 'minutes': 60}
                    ]
                }
            }
            self.calendar_service.events().insert(calendarId='primary', body=event).execute()
            print(f"✅ Evento creado para: {tarea}")
        except Exception as e:
            print(f"❌ Error creando evento para {tarea}: {e}")

    def send_gmail_alert(self, tarea, curso, fecha_entrega_str, estado, destinatario):
        if not self.gmail_ready:
            print(f"⚠️ Gmail no disponible. No se envió alerta para: {tarea}")
            return
        try:
            msg = EmailMessage()
            msg.set_content(f"La tarea '{tarea}' del curso '{curso}' venció el {fecha_entrega_str} y su estado es '{estado}'.")
            msg['Subject'] = f"⚠️ ALERTA: Tarea Vencida - {tarea}"
            msg['To'] = destinatario
            encoded_message = base64.urlsafe_b64encode(msg.as_bytes()).decode()
            create_message = {'raw': encoded_message}
            self.gmail_service.users().messages().send(userId="me", body=create_message).execute()
            print(f"✅ Alerta enviada para: {tarea}")
        except Exception as e:
            print(f"❌ Error enviando alerta para {tarea}: {e}")

    def sync_tasks_from_csv(self, csv_path, destinatario):
        hoy = datetime.now()
        with open(csv_path, 'r', encoding='utf-8') as csvfile:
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
                if estado == "Pendiente":
                    self.sync_calendar_event(tarea, curso, fecha_entrega)
                if fecha_entrega < hoy and estado != "Entregado":
                    self.send_gmail_alert(tarea, curso, fecha_entrega_str, estado, destinatario)
