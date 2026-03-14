# Instrucciones del Agente Académico

## Objetivo
Gestionar tareas escolares leyendo un archivo local, sincronizando el calendario y enviando correos de alerta.

## Reglas de Negocio
1. **Lectura**: Usa la herramienta `filesystem` para leer `data/tareas.csv`.
2. **Calendario**: 
   - Busca tareas con `Estado == "Pendiente"`.
   - Crea un evento en Google Calendar para la `Fecha_Entrega`.
   - El título debe ser: "[TAREA] {Curso}: {Tarea}".
3. **Alertas Críticas**:
   - Compara `Fecha_Entrega` con la fecha de hoy.
   - Si la fecha ya pasó y el estado no es "Entregado", envía un correo vía Gmail a mi dirección.
   - Asunto: "⚠️ ALERTA: Tarea Vencida - {Tarea}".