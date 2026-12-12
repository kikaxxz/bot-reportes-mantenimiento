# Bot de Reportes de Mantenimiento

MVP de un bot de Telegram que recibe notas de voz, las transcribe y transforma
en texto técnico seccionado y redactado en párrafos para informes de mantenimiento.

El servidor Render incorpora el paquete de Finanzas Personales desde el repositorio privado independiente `kikaxxz/finanzas-personales`, submódulo `finanzas` fijado a un commit. `pip install -r requirements.txt` instala `./finanzas/services/groq-ai`; `main.py` incorpora su mixin HTTP. La implementación y sus pruebas financieras pertenecen al otro repo. No se crea otra instancia ni otro cron.

Render debe tener acceso de GitHub al submódulo privado. El comando de arranque sigue siendo `python main.py`; `/` y `/health` mantienen el ping existente y el bot de mantenimiento mantiene su polling. Las nuevas rutas `/v1/transcribe` y `/v1/interpret` requieren el secreto `FINANCE_GATEWAY_TOKEN` y `FINANCE_GROQ_ENABLED=true`. Sin activación responden 503; con token incorrecto, 401. Mantén `GROQ_API_KEY` del servicio y activa Zero Data Retention antes de enviar información financiera real. El módulo no tiene acceso a D1 ni guarda información financiera en JSONL.

Para desarrollo: `git clone --recurse-submodules <repo>` o `git submodule update --init --recursive`, seguido de `pip install -r requirements.txt`. Cada actualización financiera se publica primero en su repo; luego se actualiza y confirma el commit del submódulo en este. Los pushes al repo financiero no despliegan automáticamente este servicio. Consulta `finanzas/services/groq-ai/README.md`.

## Flujo

1. Denis envía una nota de voz.
2. Telegram entrega el audio al bot.
3. OpenAI transcribe el audio.
4. Un modelo organiza la información sin inventar datos.
5. El bot devuelve un reporte formal listo para copiar a Word.
6. Denis puede guardar o descartar el resultado.
7. El MVP almacena el reporte y la transcripción original en `data/reports.jsonl`.

## Estructura del reporte

La IA intenta identificar, cuando existan:

- Fecha
- Trabajadores
- Área
- Equipo
- Trabajo realizado
- Tipo de mantenimiento
- Falla
- Solución
- Materiales
- Pendiente
- Estado
- Observaciones

El entregable visible NO es una tabla ni JSON. Es un texto técnico con secciones
y párrafos. El JSON se usa únicamente de forma interna.

## Instalación en Windows

### 1. Instalar Python

Se recomienda Python 3.11 o superior.

### 2. Abrir terminal en esta carpeta

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Crear el archivo `.env`

Copia `.env.example` como `.env`:

```powershell
copy .env.example .env
```

Completa:

```env
TELEGRAM_BOT_TOKEN=...
OPENAI_API_KEY=...
```

### 4. Crear el bot en Telegram

Habla con `@BotFather`, ejecuta `/newbot` y copia el token al archivo `.env`.

### 5. Ejecutar

```powershell
python main.py
```

### 6. Saber el Telegram ID de Denis

Mientras `ALLOWED_TELEGRAM_IDS` esté vacío, Denis puede escribir:

```text
/id
```

El bot responderá su ID.

Después configura, por ejemplo:

```env
ALLOWED_TELEGRAM_IDS=123456789,987654321
```

donde uno puede ser Denis y el otro el administrador.

## Ejemplo

Audio:

> Chele y Andy conectaron cuatro motores el día de hoy. Trabajaron en la parte
> de secado. También revisaron el elevador cinco porque estaba disparando el
> guardamotor. Revisaron las fases y el contactor, quedaron buenos, pero quedó
> pendiente revisar el motor mañana. Usaron cable número doce y terminales.

Salida aproximada:

```text
Fecha: 27/09/2026

Trabajadores: Chele y Andy.

Actividad 1

Área: Secado.

Equipo: Cuatro motores.

Trabajo realizado: Durante la jornada se realizó la conexión de cuatro motores
en el área de Secado.

Mantenimiento: El trabajo correspondió a una actividad de instalación.

Materiales: Para la ejecución del trabajo se utilizaron cable N.° 12 y terminales.

Actividad 2

Área: Secado.

Equipo: Elevador 5.

Trabajo realizado: Se realizó una revisión del Elevador 5 debido a un disparo
del guardamotor durante el intento de arranque.

Falla: El equipo presentaba disparos del guardamotor al intentar ponerlo en
funcionamiento.

Solución: Se verificaron las fases de alimentación y el contactor, encontrándose
ambos en condiciones normales durante la revisión realizada.

Pendiente: Quedó pendiente revisar el motor del Elevador 5 durante la siguiente
jornada.
```

## Siguiente etapa recomendada

- Corrección conversacional del borrador.
- Base de datos PostgreSQL/Supabase.
- Catálogo de trabajadores, áreas y equipos.
- Exportación automática a DOCX/PDF.
- Reportes por día, semana y mes.
- Generación de informe consolidado.
