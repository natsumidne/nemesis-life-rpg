# Historial de cambios — NÉMESIS LIFE RPG

Registro retrospectivo basado en los archivos `LEEME.txt` de las versiones conservadas. Las fechas de publicación no están documentadas. Los cambios descritos no constituyen una verificación independiente del código.

## 0.9.3 — Release Candidate

- Deshacer contextual, recuperación de hábitos, tema rápido y validación de reconocimiento.
- Incorporación de un modo de prueba en red local mediante `iniciar_red_local.bat`, para acceder desde Android.
- El modo normal conserva el acceso por localhost.
- Advertencia: el modo de red local no dispone de autenticación; utilizar datos de prueba en una red privada, no abrir puertos del router y detener el servidor al finalizar.

## 0.9.2 — Final Alpha

- Confirmación del correo oficial y canales diferenciados de sugerencias, reportes y soporte.
- Los formularios abren el cliente de correo; el usuario confirma el envío. No hay envío automático.
- Validación del formato del correo en reportes, sin comprobar la existencia del buzón.

## 0.9.1 — Alpha (antecedente documentado)

Esta versión aparece en las notas de 0.9.2 y 0.9.3, pero no se conserva como carpeta independiente en este repositorio.

- Configuración de frecuencia de hábitos con efecto a partir del día siguiente.
- Opción de deshacer el último registro durante 12 segundos.
- Actualización de fecha cada 15 segundos.
- Tema claro experimental, diseño móvil y logros plegables.
- Formularios que copian texto, sin envío de correo.
- Pruebas visuales y de medianoche pendientes según las notas de esta versión.
- Seguridad exclusivamente local; no apto como servicio multiusuario público.

## 0.9 — Alpha: Progression & Community

- Tres imágenes de evolución compartidas, conservando las anteriores como alternativa.
- Perfil independiente y rangos en los niveles 1, 5, 10, 20, 30, 50, 75 y 100.
- Límite de imagen de 2 MB.
- Contacto opcional mediante copia de mensajes, sin envío real.
- Explorer disponible para pruebas.

## 0.8 — Alpha: Product Identity

- Nombre de perfil, galería compacta y preferencias de celebraciones y sonido.
- Pie de página e historial de cambios.
- Descarga de respaldo ZIP consistente mediante SQLite y recuperación manual con el servidor cerrado.
- Restablecimiento destructivo con confirmación explícita `RESTABLECER`.
- Separación de sugerencias y reportes mediante copia de texto, todavía sin correo configurado.

## 0.7 — Adaptive Evolution

- Evolución basada en el promedio diario histórico de días con hábitos previstos; el día actual cuenta solo si está completo.
- Tres etapas: 0–49.9 %, 50–89.9 % y 90–100 %.
- Configuración de imágenes para las nuevas etapas, conservando las anteriores.
- Registro de logros previos sin notificaciones masivas al iniciar; los nuevos se notifican una vez.

## 0.6

- Accesos directos a retrato y emblema.
- Evolución por niveles con imágenes locales cargadas manualmente.
- Fecha de inicio de prueba seleccionable, únicamente para ampliar el periodo.

## 0.5.1

- Corrección de la variable `accent` no definida durante la inicialización.

## 0.5

- Bienvenida centrada y tutorial flotante.
- Finalización independiente y mejora del contraste del día actual.
- Los tutoriales se ofrecen nuevamente.

## 0.4

- Tutorial contextual por página, disponible para reabrirse.
- Selector visual, balance opcional y navegación mensual limitada.
- Corrección del envío de formularios.
- Pruebas de API con datos de ejemplo; la base de prueba no se incluye.

## 0.3

- Recorrido guiado disponible en SETTINGS.
- Objetivos simples, por cantidad y por etapas con progreso manual.
- Posibilidad de ampliar el inicio del periodo de prueba sin inventar registros.
- Conservación del almacenamiento SQLite.

## 0.2

- Selección inicial de uno a cinco hábitos y desbloqueo de espacios adicionales por nivel.
- Tres estados de registro: sin registrar, completado y no realizado.
- Corrección individual de registros anteriores, sin selección masiva.
- Migración que conserva registros y hábitos existentes, incluso si superan el nuevo límite.

## 0.1 — Prototipo web local

- Aplicación local para Windows con Python 3.9 o superior, sin necesidad de XAMPP, pip ni internet.
- Persistencia de datos mediante SQLite.
- Configuración de hábitos, XP, imágenes y color de acento desde SETTINGS.
- Metas con actualización manual y respaldo mediante copia de la carpeta `data` con el servidor detenido.
- Limitaciones iniciales: hábitos diarios, sin calendario de descansos ni vigencia histórica de cambios, sin importación Excel; los días futuros no cuentan y los porcentajes históricos se recalculan con los hábitos activos actuales.

## Notas generales

- Consultar el `LEEME.txt` de cada versión antes de ejecutar o migrar datos.
- Conservar un respaldo de `data` y detener el servidor antes de copiarla.
- Las doce versiones conservadas abarcan de 0.1 a 0.9.3. La entrada 0.9.1 es únicamente documental.
