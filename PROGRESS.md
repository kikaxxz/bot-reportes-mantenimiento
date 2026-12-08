# Progreso — instancia Render compartida

Fecha: 08/12/2026 (America/Managua).

## Implementado y comprobado

- Rama `codex/groq-gateway`: el código financiero se trasladó al repositorio privado `kikaxxz/finanzas-personales` y este repo lo incluye como submódulo `finanzas`.
- Submódulo fijado al commit `de2d35a43c7711d2535c9e64b96b489f47e46e2d`; la URL Git no incluye credenciales.
- `requirements.txt` instala `./finanzas/services/groq-ai`. El mixin instalado añade las dos rutas POST financieras; `/health`, `/` y el polling del bot de mantenimiento se conservan.
- `pip install -r requirements.txt`: correcto; wheel instalado desde el submódulo.
- `python -m unittest discover -s tests -v`: 3 pruebas HTTP aprobadas, sin llamadas Telegram/Groq reales.
- `pip check`: sin dependencias rotas. El módulo financiero tiene 11 pruebas propias en su repositorio.
- El gateway no guarda audio ni propuestas en `data/reports.jsonl`, no tiene acceso a D1 ni confirma cambios.

## Activación pendiente

La integración GitHub de Render necesita lectura del nuevo repo privado. No hay sesión ni API Render en el entorno; la consulta de instalaciones GitHub con la credencial actual devuelve 403. Publicar la rama y PR draft es posible, pero no se puede verificar el despliegue remoto aquí todavía.

En el servicio existente conservar plan Free, `python main.py` y cron de ping. Configurar `FINANCE_GATEWAY_TOKEN`, mantener `GROQ_API_KEY` y habilitar `FINANCE_GROQ_ENABLED=true` solo con organización Groq Free y ZDR confirmado. Después verificar con un mensaje sintético y configurar la URL/token en el Worker de Finanzas. No crear una segunda instancia ni activar facturación.

Para actualizar finanzas: publicar un commit probado en su repo, actualizar el checkout `finanzas` a ese SHA, confirmar el gitlink en este repo y desplegar. No usar ramas móviles como sustituto de la referencia fijada.
