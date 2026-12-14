# Decky-Sage

[Português](README.md) · [English](README.en.md) · [Español](README.es.md)

Asistente de IA para juegos en SteamOS, hecho para Decky Loader. Hoy funciona con Gemini; el plan es aceptar otros modelos (mira la hoja de ruta).

> Decky-Sage era Decky-Gemi. En la primera ejecución copia la clave, los ajustes y el historial de la carpeta antigua.

## Capturas de pantalla

Las fotos se tomaron en la fase Decky-Gemi, antes del cambio de nombre.

| | |
|---|---|
| ![Chat con captura y respuesta](docs/screenshots/screenshot-01-chat-print.jpg) | ![Atajos de juego](docs/screenshots/screenshot-02-shortcuts.jpg) |
| Pregunta con captura adjunta y respuesta en el chat | Atajos de juego plegables y botón Sin spoilers |
| ![Cuestionario de ajustes](docs/screenshots/screenshot-03-questionnaire.jpg) | ![Análisis de rendimiento](docs/screenshots/screenshot-04-performance.jpg) |
| Cuestionario de mejores ajustes | Análisis de rendimiento con la insignia del juego y encabezado fijo |

## Funciones

- Chat en el menú rápido y en pantalla completa, con el juego abierto destacado arriba.
- Preguntas por texto, por **audio** (grabación con PipeWire/PulseAudio) y con **captura** de pantalla adjunta, que se borra del equipo tras el envío.
- Atajos de juego que hacen la captura por ti: ¿Qué es esto en pantalla?, ¿A dónde voy ahora?, ¿Cómo vencer esto?, ¿Cuál es el próximo objetivo?
- **Mejores ajustes**: cuestionario (resolución, FPS objetivo de 30 a 120, framegen, FSR 4 mod, prioridad) con TDP sugerido en la respuesta.
- **Analizar rendimiento**: mide CPU, GPU, temperaturas, ventilador, consumo y batería durante 20 s, e identifica el Proton en uso; Gemini señala el cuello de botella y sugiere el mejor Proton.
- Estilo de respuesta (Corta, Normal o Detallada) y modo Sin spoilers.
- **Cambio automático de modelo** cuando se agota la cuota, con aviso en el chat y opción de elegir otro modelo.
- Botones Parar y Copiar, y una notificación cuando llega la respuesta con el menú cerrado.
- Idiomas: portugués, inglés y español (automático según Steam o elegido en Configuración).

## Instalación

1. Descarga el ZIP de la última release.
2. En Decky, usa **Instalar plugin desde ZIP** y elige el archivo.

## Clave de API

Consigue una clave gratis en https://aistudio.google.com/apikey y pégala en **Configuración → Clave de API**. También puedes importar un `.ini` desde Descargas:

```
GEMINI_API_KEY=tu_clave
GEMINI_MODEL=gemini-3.8-flash
```

En el plan gratis Google puede usar tus preguntas para mejorar sus productos, y cada modelo tiene un límite diario. La búsqueda de Google de Gemini viene desactivada.

## IAs extra y respaldo

Con **+** en Configuración, añade OpenRouter y Groq (clave escrita o `.ini` con `OPENROUTER_API_KEY` / `GROQ_API_KEY`). Sin cuota, con error o demora, el plugin pasa a la siguiente según el **Orden de respaldo**. El audio y la Búsqueda Google son solo de Gemini; Groq es solo texto. En los planes gratis, preguntas y capturas pueden registrarse o usarse.

## Hoja de ruta

**Entregado**
- [x] Chat en el menú rápido y en pantalla completa; audio; captura; historial
- [x] Atajos de juego, cuestionario de ajustes y análisis de rendimiento
- [x] Cambio automático de modelo y estilo de respuesta
- [x] Portugués, inglés y español
- [x] Renombrado a Decky-Sage, con migración de datos

**Próximos pasos**
- [ ] Estructura de varios proveedores, manteniendo Gemini por defecto
- [x] OpenRouter y Groq con respaldo automático
- [ ] Proveedores compatibles con la API de OpenAI, con opciones de plan gratis por confirmar
- [ ] Transcripción de audio para proveedores sin entrada de audio
- [ ] Cambio automático entre proveedores cuando se agote la cuota
- [ ] Publicación en la tienda de Decky

**Ideas**
- [ ] Perfiles de ajustes guardados por juego
- [ ] Atajos distintos según el género del juego
- [ ] Más métricas en el análisis de rendimiento, como FPS y 1% low desde el log de MangoHud
- [ ] Exportar el historial de conversaciones

## Créditos

by Havok027
