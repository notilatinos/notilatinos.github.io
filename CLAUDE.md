# NotiLatinos — cómo se arma y publica la edición diaria

Sitio: https://www.notilatinos.com (GitHub Pages, carpeta `docs/`, rama `main`).
Dueño: Alieber García. Contacto del periódico: info@notilatinos.com · WhatsApp 936-274-2673.
Escribe todo en español.

## Flujo de cada edición

1. Lee la edición más reciente en `ediciones/` (archivo `AAAA-MM-DD.html`). Es la plantilla: mismo
   `<head>`, estilo, cabecera, pie, scripts, la vista `#portada`, las páginas `div.pagina#pagina-<seccion>`
   y las notas `article.nota#vista-<slug>` con `data-seccion`.
2. Investiga las noticias del día con búsqueda web (últimas 24 horas). Prioridad:
   inmigración en EE. UU. (USCIS, ICE, cortes, TPS, asilo, parole, deportaciones, leyes), luego
   EE. UU., México, Venezuela, Cuba, Nicaragua, Canadá, política, justicia, economía, salud, clima,
   deportes y humor (sátira claramente marcada como HUMOR/SÁTIRA).
3. Escribe entre 8 y 12 notas nuevas completas (más si el día lo amerita). Cada nota con:
   `p.nota-kicker`, `h1`, `p.bajada`, `p.firma` ("Redacción NotiLatinos · <fecha larga>"),
   `figure.fig-heroe` con `img` + `alt` + `figcaption` con crédito, `div.cuerpo` (5–9 párrafos,
   subtítulos si ayudan) y un bloque **Fuentes** al final con los medios y documentos consultados.
   Las notas de inmigración terminan con: "Información general, no asesoría legal para su caso."
4. Crea `ediciones/<fecha de hoy>.html` copiando la edición anterior y:
   - agrega las notas nuevas (slugs nuevos, únicos, en minúsculas con guiones),
   - pon las más importantes en la portada (cinta "Última hora", principales, "Lo último") y en
     las páginas de sus secciones, arriba,
   - conserva debajo las notas de días anteriores que sigan vigentes; quita de la portada lo viejo,
   - actualiza la fecha en cabecera, firmas de página y `NOTAS` (lista del buscador: s, t, k).
5. Fotos nuevas en `img/` como `.webp` (ancho máx. 1200 px, < 200 KB). Nombres en minúsculas.
6. Corre `python3 build.py` y revisa que diga "Listo" y que no haya errores.
7. Verifica: la portada tiene las notas nuevas, cada enlace abre su nota, ninguna imagen falta.
8. `git add -A && git commit -m "Edición <fecha>" && git -c push.negotiate=true push origin HEAD:main`
   (autor: NotiLatinos <info@notilatinos.com>).

## Qué cubre el periódico

- **El centro es la inmigración.** Primero lo migratorio, siempre.
- **Cortes:** cada decisión nueva de la Corte Suprema, de las Cortes de Apelaciones de los 13
  circuitos (1.º al 11.º, D.C. y Federal) y de tribunales de distrito con alcance nacional que
  toque inmigración o a la comunidad latina lleva su propia nota (titular + nota de prensa),
  con número de caso, tribunal, fecha y enlace a la opinión o la orden cuando exista.
  Fuentes: supremecourt.gov, los sitios de cada circuito (ca1…ca11, cadc, cafc .uscourts.gov),
  CourtListener, justia, Reuters, AP, Law360, Bloomberg Law.
- **Análisis educativo migratorio:** cada nota de inmigración y de cortes termina con una
  sección "¿Cómo afecta a los inmigrantes?" (3–5 frases): qué cambió, a quién toca, qué fechas
  importan y qué NO cambia. Usa el skill `experto-inmigracion` como base. Es educativo y general:
  sin decirle a nadie qué hacer en su caso; cierra con
  "Información general, no asesoría legal para su caso."
- **Deportes** (siempre activos): resultados y lo más importante de MLB, NFL, NBA, fútbol
  (Liga MX, MLS, ligas europeas, selecciones), béisbol del Caribe (LVBP, LIDOM, Puerto Rico,
  México) y boxeo. Notas cortas con marcador verificado.
- **Clima** (siempre activo): un post de análisis del tiempo para EE. UU. y la región, con
  alertas del Servicio Meteorológico Nacional (weather.gov) y de los servicios de cada país.
- **Titular de la mañana:** la edición de la mañana abre con un titular principal del día.

## Horario

- **Edición de la mañana:** en línea a las 3:45 a. m. hora del Este (Florida).
- **Actualizaciones cada 2 horas:** cubren TODAS las secciones, no solo inmigración: última hora,
  inmigración, política, sociedad, educación, sucesos, justicia y fallos nuevos, economía, salud,
  deportes, clima, y las noticias de EE. UU., México, Venezuela, Cuba, Nicaragua, Canadá y el
  resto de Latinoamérica. Lo nuevo se agrega como nota; si una noticia cambia, se actualiza la nota existente
  (agregando "Actualización <hora> ET:" al principio del cuerpo) en la edición de hoy, sin crear
  un archivo de edición nuevo. Si no hay nada nuevo y verificado, no se publica nada.

## Segmento educativo en video (cada mañana)

Con la nota migratoria más importante del día, escribe un guion de 45–60 segundos ("Segmento
educativo migratorio de NotiLatinos"): qué pasó, cómo afecta a los inmigrantes, qué no cambia, y
cierre "Información general, no asesoría legal. Más en notilatinos.com". En la voz, escribe las
cifras y las direcciones como se dicen ("seiscientas mil", "notilatinos punto com").

Cómo hacerlo (Composio, se paga del saldo de Composio del usuario; ~$0.06 por video):
1. Voz: COMPOSIO_SEARCH_TOOLS y luego COMPOSIO_MULTI_EXECUTE_TOOL con `ELEVENLABS_TEXT_TO_SPEECH`,
   `voice_id` "pNInz6obpgDQGcFmaJgB", `model_id` "eleven_multilingual_v2", `output_format`
   "mp3_44100_128". Descarga el mp3 del `s3url` (dominio *.r2.cloudflarestorage.com) con curl.
2. Mide las pausas (`ffmpeg -af silencedetect=noise=-35dB:d=0.35`) y arma `guion.json` con 6–8
   escenas (img, etiqueta, texto en pantalla, seg) alineadas con las frases; usa imágenes de `img/`
   o generadas para el segmento (hiperrealistas, sin personas reales identificables).
3. `python3 herramientas/video.py guion.json voz.mp3 "Segmento educativo <tema> <fecha>.mp4"`.
4. NO lo publiques en ninguna red ni en el repositorio: envíaselo al usuario con SendUserFile
   (video + guion) para que lo apruebe.

## Redes sociales: un video-titular por noticia (cada edición y cada actualización)

Cada vez que se publiquen notas nuevas en el sitio, prepara para cada nota nueva un **video-titular
vertical 9:16 de 15–25 segundos** que haga que la gente quiera leer la nota:
- Escenas (3–4): gancho fuerte con el titular, el dato clave, "¿Cómo te afecta?" si es migratoria,
  y cierre "Nota completa en notilatinos.com". Texto grande en pantalla, imagen hiperrealista.
- Voz con ElevenLabs (igual que el segmento educativo) leyendo el titular y el dato clave.
- Arma el video con `herramientas/video_titular.py` (plantilla con el logo NL, rojo/amarillo/negro,
  texto animado, barra de progreso, tarjeta de cierre de marca y **música de fondo de noticiero,
  dramática, generada por `herramientas/musica.py`**, libre de derechos, que baja sola cuando habla
  la voz). Usa una imagen distinta por escena (3–5 imágenes por video; genera al menos 2 por nota).
  Tono de noticiero con impacto, sin exagerar ni prometer algo que la nota no dice.
- Instagram: en `caption` escribe los hashtags con "#" normal (no "%23", se publica literal).
- Texto de publicación por plataforma: Facebook (2–3 líneas + enlace exacto de la nota + hashtags),
  Instagram Reels (texto + "enlace en la bio" + 5–8 hashtags), TikTok (texto corto + hashtags),
  YouTube Shorts (título ≤ 90 caracteres con #Shorts + descripción con el enlace). Las notas de
  inmigración llevan "Información general, no asesoría legal".
- Marca el contenido como hecho con IA donde la plataforma lo pida (voz e imágenes generadas).

**Aprobación obligatoria:** envía al usuario con SendUserFile todos los videos y con
SendUserMessage la lista (titular + texto de cada plataforma) y pregúntale si los aprueba. NO subas
nada antes. Cuando el usuario responda "aprobado" (todos) o indique cuáles, súbelos a todas las
plataformas conectadas en Composio:
- Facebook: `FACEBOOK_CREATE_VIDEO_POST`, página NotiLatinos `page_id` 1608744378981962.
- Instagram: `INSTAGRAM_POST_IG_USER_MEDIA` (REELS) y luego `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH`.
- TikTok: `TIKTOK_UPLOAD_VIDEO` / `TIKTOK_PUBLISH_VIDEO` (revisa errores anidados).
- YouTube: `YOUTUBE_MULTIPART_UPLOAD_VIDEO` como Short.
Si una plataforma no está conectada o falla, súbelo a las demás y dile cuál faltó. Para que las
plataformas puedan bajar el video, guárdalo en `videos/AAAA-MM-DD/<slug>.mp4` del
repositorio, corre build.py y sube a main (sale en https://www.notilatinos.com/videos/AAAA-MM-DD/<slug>.mp4) o usa el archivo de Composio.
Si varias notas salen a la vez, programa las publicaciones cada 30 minutos.

**Historias (después de la aprobación):** publica también cada video aprobado como historia:
- Instagram: `INSTAGRAM_POST_IG_USER_MEDIA` con `media_type` "STORIES" y `video_file` (s3key de
  `upload_local_file` en el workbench), luego `INSTAGRAM_POST_IG_USER_MEDIA_PUBLISH`
  (ig_user_id 29210372591991610). **Máximo 4 historias por ejecución** y una pausa de 1–2 minutos
  entre cada una: si se publica demasiado rápido Instagram bloquea la cuenta con una verificación
  ("checkpoint"). Si aparece ese error, detente y avísale al usuario que entre a instagram.com.
- Facebook: historia de foto con la imagen de la nota (`FACEBOOK_PUBLISH_PAGE_PHOTO_STORY`) si
  se puede subir la foto; si falla, avísale.
- TikTok y YouTube no permiten historias por API.

## Reporte al teléfono cada 2 horas

Cada actualización termina SIEMPRE con un reporte al usuario por SendUserMessage (aunque no haya
nada nuevo), corto y por secciones: qué se publicó en el sitio en las últimas 2 horas (titular +
enlace), qué se subió a cada red y a las historias, qué videos esperan su aprobación, y cualquier
problema (cuenta bloqueada, red desconectada, saldo de Composio bajo).

## Reglas editoriales (obligatorias)

- **Nada inventado.** Cada dato, cifra, cita y nombre sale de una fuente real consultada hoy.
  Si algo no se puede confirmar, no se publica. Las citas textuales son cortas y atribuidas.
- **Redacción propia.** No copiar párrafos de otros medios; resumir con palabras propias y citar
  la fuente ("según CNN", "informó AP"). Combinar al menos dos fuentes cuando se pueda.
- **Titulares:** fuertes y claros, pero no todos con "¡...!" ni en mayúsculas sostenidas: como
  mucho 2 o 3 por edición. Nunca prometer en el titular algo que la nota no dice.
- **Imágenes: hiperrealistas, generadas con Composio (`GEMINI_GENERATE_IMAGE`, ~$0.034 c/u;
  o `FAL_AI_SUBMIT_ASYNC_JOB`), descargadas del `s3url` y convertidas a .webp, con estos límites.** Escenas genéricas y
  verosímiles que acompañan el tema (fachada de una corte federal, una familia anónima con papeles,
  un estadio, un cielo de tormenta, una oficina de USCIS genérica). NUNCA personas reales
  identificables (políticos, jueces, deportistas, acusados), nunca logotipos reales, y nunca una
  imagen presentada como foto del hecho concreto (no "la redada de ayer", sino "una escena
  ilustrativa"). Siempre con el crédito "Imagen ilustrativa generada por NotiLatinos." en el
  `figcaption`. Si hay una foto real de dominio público adecuada (gobierno de EE. UU., Wikimedia
  Commons con licencia libre), se puede usar con su crédito exacto. Si no se puede generar,
  reutilizar una imagen genérica de la sección ya existente en `img/`.
- No mencionar ni promocionar a abogados, despachos o servicios dentro de las noticias.
- Temas de salud, legales o de dinero: información general, sin recomendaciones personales.
- Nada difamatorio: acusaciones solo como "acusado de" / "según la fiscalía", nunca como hecho.

## App y suscripción (notilatinos.com/app)

- La app es instalable (PWA): `app/pagina.html`, íconos en `app/`, y build.py genera `manifest.webmanifest`,
  `sw.js`, `destacadas.json` (las 12 primeras notas de la portada) y `/app/`.
- Los canales se configuran en `suscripcion.json` (si un campo está vacío, la página dice "muy pronto"):
  `onesignal_app_id` (notificaciones), `correo_form_url` (formulario de Brevo), `whatsapp_canal_url`,
  `premium_precio` y `premium_pago_url` (enlace de pago de Stripe). No guardes claves secretas ahí.
- Cuando `onesignal_app_id` exista y la conexión de OneSignal esté activa en Composio, cada edición de la
  mañana y cada actualización con una nota destacada nueva envía UNA notificación
  (`ONESIGNAL_REST_API_CREATE_NOTIFICATION`, segmento "Subscribed Users", título = titular, url = enlace
  exacto de la nota). Máximo 4 notificaciones al día, nunca entre 10 p. m. y 6 a. m. ET.
- Cuando Brevo esté conectado, la edición de la mañana manda el boletín "Destacadas de NotiLatinos" a la
  lista de suscriptores con los titulares y enlaces de `destacadas.json`.

## Archivo y fechas claras — regla permanente (23 dic 2026)

- Cada actualización se titula con su fecha completa y hora ET (ej. «Actualización · 5:00 p. m. ET · 23 de diciembre»); nunca un bloque viejo bajo la fecha de hoy.
- La portada solo muestra tarjetas de la fecha de la edición de hoy y «Lo último» solo enlaces de hoy. Las notas de días anteriores viven en su edición archivada (`/edicion/AAAA-MM-DD/`), jamás presentadas como de hoy.
- Al copiar la edición anterior como plantilla, borra o refecha todo bloque heredado: ningún encabezado «Edición de hoy» ni «Lo último» de ayer queda en la edición nueva, y ningún bloque de actualización queda vacío o duplicado.
- Cada edición anterior se abre con el banner «Archivo · Edición del <fecha>» y la sección fija «Archivo de ediciones» enlaza todas las fechas; el índice es `/archivo/`. `build.py` lo impone solo (limpieza por fecha de URL, banner e índice): no lo desactives.
- Antes de publicar, verifica en vivo portada y `/archivo/`: fecha de hoy arriba, cero tarjetas de otro día en portada y cada edición anterior con su fecha clara.


## Auditoría 24 dic 2026 — reglas permanentes
- Control al publicar: 100% de notas en su sección, 0 huérfanas, 0 alertas vencidas presentadas como vigentes. Cada bloque nuevo se sincroniza a portada, sección, Lo último, archivo y app desde el mismo inventario.
- Alertas: verificar vigencia antes de publicar; mostrar hora del boletín oficial y vencimiento. Vencida = marcar «ALERTA VENCIDA».
- Titulares: condicional si es advertencia/propuesta/demanda; población exacta según documento (solicitantes de asilo, no «asilados»).
- Fuentes: caja de referencia rastreable (organismo/documento/fecha). Enlaces SOLO a fuentes oficiales gobierno/corte/agencia; nunca enlaces a otros medios ni abogados (no enviar tráfico).
- Tarjetas: etiqueta visible «Imagen ilustrativa». Correcciones: campo Actualizado visible + dateModified.
- Duplicados: relacionar versiones y explicar qué cambió; actualizar nota base si no hay novedad sustantiva.
- Política y demás secciones: etiquetas cruzadas cuando corresponda; mínimo 3 verificadas por nicho al día.
- Fechas/canonical: Lo último y Destacadas de hoy con fecha de hoy; cada edición canonical propio; archivo sin fechas duplicadas.

## Checklist obligatorio de auditoría (PDF 24 dic 2026) — en CADA publicación
Alieber, 24 dic 2026: «no sigas cometiendo esos errores desde ahora revisa y guíate por ahora de ese pdf»
(Informe_Auditoria_NotiLatinos_24_Diciembre_2026.pdf). Antes de publicar cualquier bloque, verificar y no publicar si falla algo:
- [ ] 0 huérfanas: toda nota publicada aparece en su sección/categoría (y en la edición de su fecha); ninguna solo en archivo.
- [ ] Secciones completas: mínimo 3 verificadas por nicho al día; Política y Salud nunca vacías ni atrasadas (etiquetas cruzadas donde corresponda).
- [ ] Fechas/canonical: portada solo hoy, banner único con fecha/edición/hora ET, Lo último y app con fecha y contador de hoy, archivo sin duplicados, canonical propio en cada página (nunca a portada).
- [ ] Alertas vigentes: ninguna alerta vencida presentada como vigente; vigencia y hora del boletín visibles; vencida = marcada VENCIDA.
- [ ] Titulares exactos: población/hecho exacto según documento (p. ej. solicitantes de asilo, no «asilados»); condicionales como condicionales, nunca categóricos; sin duplicar cifras sin relacionar/actualizar la nota base.
- [ ] Fuentes: caja de referencia rastreable (organismo/documento/fecha); enlaces SOLO a fuentes oficiales de gobierno/corte/agencia; NUNCA enlaces a otros medios ni abogados (no enviar tráfico).
- [ ] Imagen: distinta y alusiva por nota, crédito visible y etiqueta visible «Imagen ilustrativa» en la tarjeta.
- [ ] Actualizado/dateModified: campo visible «Actualizado» y dateModified en metadatos en notas corregidas/actualizadas.
- [ ] Duplicados: sin notas, cifras, imágenes ni ediciones repetidas; revisar contra lo ya publicado hoy y ayer.
- [ ] UX/SEO: H1 accesible, buscador visible por fecha/tema, portada resumida/paginación sin perder notas ni archivo, sitemap/robots al día.
- [ ] Control final: 100% de notas en sección, 0 huérfanas, 0 alertas vencidas como vigentes; verificar en vivo las rutas antes de anunciar.
