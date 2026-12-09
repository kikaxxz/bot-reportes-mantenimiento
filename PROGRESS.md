# Progreso — instancia Render compartida

Fecha: 08/12/2026 (America/Managua).

## Implementado y comprobado

- Rama `codex/groq-gateway`: el código financiero se trasladó al repositorio privado `kikaxxz/finanzas-personales` y este repo lo incluye como submódulo `finanzas`.
- Submódulo fijado al commit `726eeb0`; la URL Git no incluye credenciales.
- `requirements.txt` instala `./finanzas/services/groq-ai`. El mixin instalado añade las dos rutas POST financieras; `/health`, `/` y el polling del bot de mantenimiento se conservan.
- `pip install -r requirements.txt`: correcto; wheel instalado desde el submódulo.
- `python -m unittest discover -s tests -v`: 3 pruebas HTTP aprobadas, sin llamadas Telegram/Groq reales.
- `pip check`: sin dependencias rotas. El módulo financiero tiene 13 pruebas propias en su repositorio.
- El gateway no guarda audio ni propuestas en `data/reports.jsonl`, no tiene acceso a D1 ni confirma cambios.

## Activación y actualización de texto/categorías

- El propietario confirmó Groq Free/ZDR el 08/12/2026. La lectura del submódulo privado y las variables ya funcionan en la instancia existente.
- Gateway 0.3.0: admite catálogo de categorías por usuario/tipo y contexto de aclaraciones, reutiliza categorías equivalentes y propone nuevas cuando corresponde. Solo produce propuestas; confirmar y guardar sigue siendo responsabilidad del Worker. La revisión semántica remota detectó veterinaria como Salud: se precisó que el cuidado animal reutiliza su categoría específica o propone Mascotas, separado de salud humana. La elección de categoría explícita del usuario prevalece sobre las reglas automáticas.
- Instalación desde el submódulo actualizado: correcta; 3 pruebas HTTP de mantenimiento y `pip check` aprobados. El repositorio financiero comprobó 73 pruebas TypeScript y 13 Python.
- Se publica este puntero para el despliegue automático existente; la comprobación remota del nuevo contrato se registra en el PROGRESS del proyecto financiero. Se conservan plan Free, salud, polling y ping externo.

Para actualizar finanzas: publicar un commit probado en su repo, actualizar el checkout `finanzas` a ese SHA, confirmar el gitlink en este repo y desplegar. No usar ramas móviles como sustituto de la referencia fijada.


## Monedas y tasa explícita (0.3.0)

El item financiero ahora contiene exchangeRateNioPerUsd nullable como texto decimal en córdobas por US$1. La propuesta conserva monto/moneda originales, y una respuesta «a 36.5» completa solo la tasa del borrador. Este servicio no convierte ni calcula saldos; Worker/D1 validan, muestran y aplican la conversión al confirmar. Contrato nuevo compatible con el Worker anterior que ignora ese campo.

Wheel instalado desde el submódulo: 13 pruebas Python del módulo y 3 HTTP de mantenimiento aprobadas; pip check sin errores. Solo se actualiza el puntero y esta documentación; misma instancia Free, polling, salud, ping y secretos.
