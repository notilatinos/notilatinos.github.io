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

## Reglas editoriales (obligatorias)

- **Nada inventado.** Cada dato, cifra, cita y nombre sale de una fuente real consultada hoy.
  Si algo no se puede confirmar, no se publica. Las citas textuales son cortas y atribuidas.
- **Redacción propia.** No copiar párrafos de otros medios; resumir con palabras propias y citar
  la fuente ("según CNN", "informó AP"). Combinar al menos dos fuentes cuando se pueda.
- **Titulares:** fuertes y claros, pero no todos con "¡...!" ni en mayúsculas sostenidas: como
  mucho 2 o 3 por edición. Nunca prometer en el titular algo que la nota no dice.
- **Imágenes:** nunca fotos falsas que parezcan reales de un hecho o de una persona real.
  Preferir fotos de dominio público (gobierno de EE. UU., Wikimedia Commons con licencia libre) con
  crédito exacto. Si se usa una ilustración generada, que sea claramente ilustración, sin personas
  reales identificables, y con el crédito "Imagen ilustrativa generada por NotiLatinos." Si no hay
  imagen adecuada, reutilizar una ilustración genérica de la sección ya existente en `img/`.
- No mencionar ni promocionar a abogados, despachos o servicios dentro de las noticias.
- Temas de salud, legales o de dinero: información general, sin recomendaciones personales.
- Nada difamatorio: acusaciones solo como "acusado de" / "según la fiscalía", nunca como hecho.
