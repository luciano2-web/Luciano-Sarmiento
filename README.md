# Félix / GatoGPT — robot gato de código abierto con ESP32

<p align="center">
  <img src="assets/felix-portada.gif" alt="Franja animada en verde y azul">
</p>


Félix (GatoGPT) es un gato robótico casero de código abierto basado en ESP32. El proyecto incluye firmware en MicroPython, una app para Android con Python y Kivy y un simulador que puedes probar gratis desde el navegador. El montaje y las pruebas del robot físico están previstos para 2027.

**[Probar el simulador de Félix](https://felix-gatogpt-simulador.lucian15.chatgpt.site/)** · **[Colaborar en GitHub](https://github.com/luciano2-web/Luciano-Sarmiento/issues/61)**

## Así se imagina Félix

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/felix-como-me-imagino.webp">
  <img src="assets/felix-retrato.gif" width="344" alt="Félix curiosea entre las hojas, juega con una hoja dorada y descansa al anochecer.">
</picture>

> «Cuando me imagino como gato, tengo el pelo negro y blanco, ojos brillantes y muchas ganas de curiosear».

Ilustraciones del personaje basadas en el [retrato guía](assets/felix_concept.jpg). Descubre [cómo será su cuerpo de robot](#cómo-será-el-robot-físico) en el [Taller 3D](https://felix-taller-3d.lucian15.chatgpt.site/).

## Del toque a la expresión

```mermaid
flowchart LR
    A["Sensor táctil"] --> B["Firmware ESP32"]
    B --> C["Evento enviado a la app"]
    C --> D["Reacción de Félix"]
```

<img src="assets/felix-oled.gif" width="384" alt="Ilustración de una pantalla OLED con ojos que parpadean y cambian de expresión.">

La animación ilustra cómo podría verse una expresión en la pantalla OLED.

### Prueba el sensor virtual en dos minutos

1. Abre el [simulador de Félix](https://felix-gatogpt-simulador.lucian15.chatgpt.site/) y busca **Sensor capacitivo**.
2. Pulsa **Un toque** y después **Doble toque**. Observa qué cambia en la pantalla OLED virtual.
3. Si quieres ayudar, comparte el resultado en la [primera misión del proyecto](https://github.com/luciano2-web/Luciano-Sarmiento/issues/61#issuecomment-7298444597). Basta una línea `móvil o PC · un toque: … · doble toque: …`.

---

<div align="center">

[![License](https://img.shields.io/badge/License-Apache%202.0-1A237E?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.9%2B-A7D8FF?style=for-the-badge&logo=python)](https://www.python.org/)
[![Kivy](https://img.shields.io/badge/Kivy-2.2%2B-39FFB6?style=for-the-badge&logo=kivy)](https://kivy.org/)
[![ESP32](https://img.shields.io/badge/ESP32-WROOM--32-1A237E?style=for-the-badge)](https://www.espressif.com/)

[![Stars](https://img.shields.io/github/stars/luciano2-web/Luciano-Sarmiento?style=social)](https://github.com/luciano2-web/Luciano-Sarmiento/stargazers)
[![Forks](https://img.shields.io/github/forks/luciano2-web/Luciano-Sarmiento?style=social)](https://github.com/luciano2-web/Luciano-Sarmiento/network/members)
[![Issues](https://img.shields.io/github/issues/luciano2-web/Luciano-Sarmiento)](https://github.com/luciano2-web/Luciano-Sarmiento/issues)

</div>

---

## 📺 Canal de YouTube

Conoce a Félix / GatoGPT, el gato robot de código abierto con ESP32. En el canal compartimos cómo funciona por dentro y cómo avanza el proyecto.

**[Ver los vídeos de Félix en YouTube](https://www.youtube.com/@Luciano-sarmientofel/videos)**

¿Quieres diseñar su cuerpo? Abre el [Taller 3D de Félix](https://felix-taller-3d.lucian15.chatgpt.site) y consulta el [concurso de carcasas](https://github.com/luciano2-web/Luciano-Sarmiento/issues/82).

---

## ✨ Visión general

Félix / GatoGPT es un proyecto open-source en desarrollo que explora la integración de inteligencia artificial, software móvil y hardware basado en ESP32 en un robot con forma de gato. El objetivo es construir un prototipo físico capaz de interactuar mediante conversación y respuestas programadas.

Este proyecto busca explorar una idea simple pero fascinante:

La personalidad de Félix es una capa de comportamiento diseñada mediante software. Las expresiones y reacciones del proyecto son respuestas programadas; no implican conciencia, emociones ni experiencias subjetivas.

---

## 🧠 Características principales

- Motor de conversación con IA en desarrollo; la experiencia completa de extremo a extremo aún está pendiente de integración y validación.
- Personalidad felina y estilo propio
- Interfaz móvil con Kivy
- Módulos de audio/voz en desarrollo; conversación de extremo a extremo pendiente
- Módulos de firmware ESP32 en desarrollo; integración física completa pendiente
- Simulador web para probar sin hardware
- Arquitectura abierta y extensible
- Diseño pensado para proyectos maker e investigación creativa

---

## 🔎 Estado técnico transparente

Esta tabla distingue el código que ya existe de las funciones que todavía no están completas. **Que un módulo esté en el repositorio no significa que esté validado en el robot físico.**

| Área | Estado | Qué se puede afirmar hoy |
|---|---|---|
| App móvil Kivy | <strong>Implementado parcialmente</strong> | Chat visual, ajustes de modelo/API y cliente BLE están en desarrollo; la prueba de instalación en tablet sigue pendiente. |
| Firmware de pantalla/audio/comunicación | <strong>Implementado parcialmente</strong> | Hay módulos separados; falta integrarlos y probarlos juntos en una placa concreta. |
| Simulador web | <strong>Disponible</strong> | Permite explorar una representación de Félix; no equivale a hardware real. |
| Sensor táctil | <strong>Prototipo de software</strong> | Hay módulo táctil, punto de entrada del firmware y comunicación BLE; falta validar el conjunto físicamente. |
| Servos y movimiento | <strong>Planeado</strong> | Los modelos, alimentación, conexiones y control todavía deben definirse. |
| Cámara y visión | <strong>Implementado parcialmente</strong> | La app admite captura de imágenes y video desde una ESP32-CAM por red. El código también permite mostrar un fotograma reciente en la OLED. Falta validar el conjunto en el robot físico. |
| Comunicación móvil ↔ ESP32 sin nube | <strong>Implementado parcialmente</strong> | La app detecta ESP32 por BLE y valida el servicio NUS y el saludo del protocolo; falta validarlo con la placa real. |
| API de chat en la app | <strong>Implementado parcialmente</strong> | Configura un endpoint Chat Completions; la clave se mantiene en memoria. Compatibilidad de cada proveedor pendiente de probar. |
| Prototipo físico | <strong>Planeado para 2027</strong> | La construcción espera a disponer de materiales y revisar el diseño. |

**Regla de publicación:** cada PR debe indicar si lo mostrado es código, simulación o una prueba realizada en hardware real. No se anunciará una función como terminada hasta que sus criterios de aceptación se hayan comprobado.

---

## 🏗️ Arquitectura del sistema

```mermaid
flowchart TD
    subgraph Hardware["💻 Hardware (ESP32)"]
        A[ESP32 DevKit] --> B[OLED 0.96-inch I2C]
        A --> C[Micrófono INMP441 I2S]
        A --> D[Parlante 3W]
        A --> E[Power Bank]
    end
    
    subgraph Mobile["📱 App móvil"]
        F[Kivy UI] --> G[Chat Engine]
        G --> H[Modelos de IA]
        F --> I[Audio Handler]
        F --> J[Cliente BLE NUS]
    end
    
    subgraph Cloud["☁️ Opcional: Nube"]
        K[(Hugging Face)] --> H
    end
    
    J <-->|BLE NUS: prueba física pendiente| A
    H -->|Respuestas| F
    I -->|Voz| D
    C -->|Audio| A
    
    style Hardware fill:#1A237E,stroke:#fff,color:#fff
    style Mobile fill:#A7D8FF,stroke:#1A237E,color:#1A237E
    style Cloud fill:#39FFB6,stroke:#1A237E,color:#39FFB6
```

---

## 🧩 Componentes principales

### 💻 Componentes base (estimación, no presupuesto total)

| Componente | Modelo | Precio (USD) | Función |
|------------|--------|--------------|---------|
| **Microcontrolador** | ESP32-WROOM-32 | $8 - $12 | Cerebro del sistema |
| **Pantalla OLED** | SSD1306 0.96" I2C | $3 - $6 | Mostrar expresiones |
| **Micrófono** | INMP441 I2S | $2 - $4 | Capturar voz |
| **Parlante** | 4Ω 3W | $2 - $5 | Reproducir voz |
| **Protoboard** | 400 puntos | $5 - $10 | Montaje |
| **Power Bank** | 5V/2A | $10 - $20 | Alimentación |
| **Servos** | Modelo y alimentación por definir | Por definir | Movimiento de cabeza y cola (servo_head / servo_tail) |
| **Sensor táctil** | TouchPad capacitivo GPIO 32 (ESP32 clásico) | Incluido en el chip + electrodo | Detectar gestos táctiles (requiere validar placa y montaje) |
| **Cámara** | ESP32-CAM como módulo de red opcional | Por definir | Proporciona imágenes y video a la app. El montaje definitivo y las pruebas físicas están pendientes. |

**Nota sobre el tacto:** el módulo `src/firmware/touch_sensor.py`, incorporado mediante el PR #40, implementa la lógica para traducir un toque corto en `pet`, dos toques rápidos en `annoyed` y una pulsación larga en eventos de inicio/fin de pulsar-para-hablar. Sus pruebas de software no sustituyen una prueba en placa: ya está conectado al flujo del firmware; el audio y la validación física siguen pendientes.

**Nota sobre la cámara:** el software de la app usa una ESP32-CAM por red. La selección de piezas, la alimentación, el montaje y la validación en el robot físico siguen pendientes. Consulta el [Issue #39](https://github.com/luciano2-web/Luciano-Sarmiento/issues/39).

**Nota sobre el presupuesto:** los precios son orientativos y pueden variar según proveedor y país. La suma no es un presupuesto cerrado ni garantiza un costo inferior a USD 50. No incluye servos (modelo, cantidad y alimentación pendientes), cámara, herramientas, envío ni posibles componentes adicionales.

**Nota sobre servos:** la convención documental del proyecto es `servo_head` para la cabeza y `servo_tail` para la cola. El firmware todavía no incluye un módulo de control de servos. Consulta la [lista de componentes](docs/hardware/components.md) antes de definir conexiones o pines.

→ [Ver lista completa de componentes](docs/hardware/components.md)

### ⚙️ Software

| Componente | Tecnología | Descripción |
|------------|-------------|-------------|
| **Firmware** | MicroPython | Control del hardware ESP32 |
| **App móvil** | Kivy + Python | Interfaz de usuario |
| **IA** | PyTorch + Transformers | Modelos de lenguaje |
| **Imágenes** | Diffusers | Generación visual |

---

## 🚀 Instalación y primera prueba

- **Explorar sin instalar:** abre el [simulador web de Félix](https://felix-gatogpt-simulador.lucian15.chatgpt.site).
- **Probar el código:** sigue la [guía de instalación paso a paso](docs/mobile/setup.md), con entorno virtual para Windows, macOS y Linux.
- **Android:** existe una APK de depuración compilada por GitHub Actions. Instálala desde el artefacto del workflow y sigue la [guía móvil](docs/mobile/setup.md); la validación con tablet y ESP32 físico sigue pendiente. **iOS:** no hay instalación validada.

Desde la raíz del proyecto, la entrada de la app modular es:

```bash
python -m src.mobile.main
```

La guía explica la interfaz, el cliente API, los modelos externos mediante MNN Chat y la conexión BLE. Sin un motor configurado, Félix informa que falta conectar la IA en vez de fingir una respuesta generada.

¿Primera contribución? Mira los issues etiquetados `good first issue`.

---

## 🧪 Comandos disponibles

| Comando | Descripción | Ejemplo |
|---------|-------------|---------|
| `@gatimage` | Generar imagen | `@gatimage un gato estudiando matemáticas` |
| `@help` | Mostrar ayuda | `@help` |
| `clear` | Limpiar el chat | `clear` |
| `quit` | Salir de la aplicación | `quit` |

---

## Cómo será el robot físico

![Franja animada en verde y azul](assets/felix-cuerpo.gif)

El cuerpo de Félix sigue en diseño y el montaje del prototipo está previsto para 2027.

- **[Abrir el Taller Félix 3D](https://felix-taller-3d.lucian15.chatgpt.site/)** para explorar una carcasa digital y guardar tu diseño.
- **[Participar en el concurso 3D (#82)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/82)** para compartir tu propuesta, un render o archivos de impresión.
- **[Coordinar el montaje y enviar el video (#114)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/114)** si ya tienes componentes compatibles. Comenta qué tienes y qué puedes probar. Cuando se acuerde el montaje y hagas la prueba, comparte en ese issue una foto y un video corto con lo que funcionó.

---

## 🐾 Personalidad de Félix

![Franja animada en verde y azul](assets/felix-personalidad.gif)


Félix utiliza una personalidad conversacional inspirada en el comportamiento de un gato, con un estilo amistoso, curioso y juguetón.

### ✨ Reglas de personalidad

| Aspecto | Descripción |
|---------|-------------|
| **Nombre** | Félix (o GatoGPT) |
| **Tipo** | Asistente de IA con personalidad felina simulada |
| **Creador** | Luciano |
| **Personalidad** | Amistoso, curioso, juguetón, sabio |
| **Estilo** | Cercano, tierno, útil |
| **Frases felinas** | “miau”, “prrr”, “mrrr” (máximo 2 por respuesta) |

### ❌ Lo que Félix no hace
- ❌ No oculta que es un sistema de IA cuando se le pregunta
- ❌ No usa términos humanos como “manos” o “dedos”
- ❌ No genera contenido peligroso o ilegal
- ❌ No comparte información personal

→ [Ver sistema completo de personalidad](src/core/personality.py)

---

## 🏆 Niveles y colaboradores

Consulta [CONTRIBUTOR_LEVELS.md](CONTRIBUTOR_LEVELS.md) para conocer el sistema de reconocimiento simbólico de contribuciones. Los niveles no conceden permisos técnicos ni sustituyen los permisos configurados en GitHub.

<!-- BADGES-START -->
| Nivel | Nombre | Regla |
|---|---|---|
| 1 | 👾 Pixel | 1 PR integrado |
| 2 | 🐝 Flyer | 3 PR integrados |
| 3 | 🐧 Penguin | 5 PR integrados |
| 4 | 🦝 Raccoon | Asignación manual del mantenedor |
| 5 | 🦊 Fox | Asignación manual del mantenedor |
| 6 | 🐺 Wolfy | Asignación manual del mantenedor |
| 7 | 🦉 Buhny | Asignación manual confirmada por Luciano |
| Especial | 🐱 Kitten | Exclusivo y permanente para `luciano2-web` |
| Reservado | 🐦‍🔥 Fénix | **Nadie lo tiene. Solo Luciano puede autorizar su concesión expresamente.** |

 > Esta tabla identifica el reconocimiento actual del proyecto; cualquier actualización debe reflejar contribuciones verificadas.

---

## 📁 Estructura del proyecto

```text
Luciano-Sarmiento/
├── docs/                          # Documentación
│   ├── ARCHITECTURE.md           # Arquitectura general
│   ├── PLAN_CUMPLIMIENTO_PROMESAS.md
│   ├── hardware/
│   │   ├── components.md         # Lista de componentes
│   │   └── assembly.md           # Guía de montaje
│   ├── firmware/
│   │   ├── flashing.md           # Guía para flashear ESP32
│   │   └── examples.md           # Ejemplos de MicroPython
│   └── mobile/
│       └── setup.md              # Configuración de la app
│
├── scripts/
│   └── update_levels.py          # Detección automática de niveles
│
├── src/
│   ├── core/
│   │   ├── personality.py        # Sistema de personalidad
│   │   └── constants.py          # Constantes globales
│   ├── mobile/
│   │   ├── main.py               # App principal
│   │   ├── chat_engine.py        # Motor de chat
│   │   ├── image_engine.py       # Motor de imágenes
│   │   └── requirements_mobile.txt
│   └── firmware/
│       ├── bluetooth_bridge.py
│       ├── audio_handler.py
│       └── display.py
│
├── .github/workflows/
│   ├── levels.yml                # Niveles automáticos
│   └── welcome.yml               # Bienvenida automática
│
├── assets/                       # Recursos visuales
│   ├── felix_concept.jpg
│   └── felix_robot_simulator.html
│
├── tests/                        # Pruebas
│   ├── test_personality.py
│   └── test_chat_engine.py
│
├── CONTRIBUTORS.json             # Fuente de verdad de contribuciones
├── CONTRIBUTORS.md               # Tabla humana de colaboradores
├── CONTRIBUTING.md               # Cómo contribuir
├── CODE_OF_CONDUCT.md            # Código de conducta
├── LICENSE                       # Licencia Apache 2.0
├── README.md                     # Documentación principal
└── .gitignore
```

---

## 🎯 Roadmap

- [ ] Documentar y validar un sistema de reconocimiento de contribuciones
- [x] Bienvenida automática en issues y PRs
- [ ] Mejorar la integración de voz
- [ ] Añadir más expresiones faciales físicas
- [ ] Mejorar la personalidad con memoria contextual
- [ ] Soporte para más modelos de IA
- [ ] Optimizar la app móvil para Android
- [ ] Publicar guías más detalladas de montaje y firmware
- [ ] Demo reproducible con capturas reales

---

## 🧑‍💻 Contribuir

Las contribuciones son bienvenidas. No hace falta trabajar en todas las áreas ni tener experiencia avanzada: puedes elegir una tarea pequeña y pedir orientación.

### 👉 ¿Es tu primera vez? Empieza aquí

Comenta en el [issue de entrada](https://github.com/luciano2-web/Luciano-Sarmiento/issues/61) con una línea sobre qué te interesa. Ahí te indicamos la tarea más pequeña que encaje contigo.

### Tareas abiertas para nuevos colaboradores

- [Traducir el README al inglés (#9)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/9) — ideal para empezar.
- [Diseñar el logo de Félix (#10)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/10).
- [Capturas reales de la app (#29)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/29).
- [Ampliar pruebas de personalidad (#28)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/28).
- [Simulador de Félix en terminal (#8)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/8).

### Áreas del proyecto

- [Firmware ESP32 (#42)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/42) — punto de entrada y coordinación de periféricos.
- [App móvil y comunicación local (#37)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/37) y [directorio de proveedores (#38)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/38).
- [Diseño mecánico y CAD (#36)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/36) — diseño felino; construcción física aplazada hasta 2027.
- [Sensores y visión (#44)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/44) — tacto e integración de la cámara.
- [Calidad, pruebas y documentación (#43)](https://github.com/luciano2-web/Luciano-Sarmiento/issues/43).
- [Ver todas las tareas abiertas](https://github.com/luciano2-web/Luciano-Sarmiento/issues).

Si quieres ayudar, elige un issue, comenta qué parte te interesa y espera confirmación antes de empezar cambios grandes. Las tareas deben indicar qué archivos tocar, qué resultado se espera y cómo comprobarlo.

Consulta la guía de contribución aquí:

- [CONTRIBUTING.md](CONTRIBUTING.md)

---

## 🤝 Comunidad

### ❓ ¿Dudas?
- Abre un [Issue](https://github.com/luciano2-web/Luciano-Sarmiento/issues) con la etiqueta `question`
- Revisa la [documentación](docs/ARCHITECTURE.md)
- Consulta la [guía de comunidades técnicas y difusión respetuosa](docs/COMMUNITY_OUTREACH.md)

### 🐛 ¿Encontraste un bug?
- Abre un [Issue](https://github.com/luciano2-web/Luciano-Sarmiento/issues) con la etiqueta `bug`
- Incluye:
  - Descripción del problema
  - Pasos para reproducirlo
  - Capturas o logs

---

## 📚 Tecnologías usadas

<div align="center">

| Tecnología | Versión | Uso |
|------------|----------|-----|
| [Python](https://www.python.org/) | 3.9+ | Lenguaje principal |
| [Kivy](https://kivy.org/) | 2.2+ | Interfaz gráfica |
| [PyTorch](https://pytorch.org/) | 2.0+ | Inferencia de IA |
| [Transformers](https://huggingface.co/docs/transformers/) | 4.30+ | Modelos de lenguaje |
| [Diffusers](https://huggingface.co/docs/diffusers/) | - | Generación de imágenes |
| [MicroPython](https://micropython.org/) | - | Firmware ESP32 |
| [ESP-IDF](https://www.espressif.com/en/products/sdks/esp-idf) | - | Alternativa para ESP32 |

</div>

---

## 📖 Recursos adicionales

- [Wiki](https://github.com/luciano2-web/Luciano-Sarmiento/wiki) - Documentación detallada
- [Issues abiertos](https://github.com/luciano2-web/Luciano-Sarmiento/issues) — espacio principal para coordinar contribuciones y preguntas.
- No hay todavía un servidor de Discord ni un video físico publicado; se anunciarán aquí cuando existan.

---

## ❤️ Agradecimientos

- A **Luciano** por crear este proyecto único
- A todos los colaboradores que aportan ideas, mejoras y energía
- A la comunidad open-source por hacer posible proyectos como este

---

<div align="center">

**🐱 Félix te espera… Ronronea… 🐾**

*Hecho con ❤️ para Luciano y todos los amantes de los gatos y la IA.*

</div>

---

## Modelo 3D y conexiones (Felix)

- [Modelo 3D del cuerpo](assets/felix_model.png) — chasis, placa de electrónica, bahía de cámara, paso de USB y 6 soportes de servo (4 patas, cuello y cola), con anclajes removibles.
- [Esquema de conexiones](assets/felix_connections.png) — ESP32 + ESP32-CAM, OLED I2C, touch de 4 canales, 6 servos y alimentación separada 5 V/GND.

### Componentes (actualizado)

Faltaban microfonía y audio: agregar módulo de micrófono I2S/INMP441 y un módulo de audio/TTS si se quiere voz. En lugar de power bank, usar pack de baterías con salida USB (o UBEC 5 V/3 A) y cable USB para el teléfono.

| Componente | Cantidad | Estado |
| --- | --- | --- |
| ESP32 DevKit | 1 | necesario |
| ESP32-CAM | 1 | necesario si hay cámara |
| Servo MG996R | 6 | necesario (4 patas + cuello + cola) |
| OLED SSD1306 0.96" I2C | 1 | necesario |
| Módulo touch 4 canales | 1 | necesario |
| Módulo micrófono INMP441 | 1 | **faltante** |
| Módulo audio/TTS | 1 | **faltante** (opcional) |
| Batería + UBEC 5 V/3 A o pack con salida USB | 1 | necesario (reemplaza power bank) |
| Cable USB para teléfono | 1 | necesario |
| Fuente/cables, jumper, PCB | - | necesario |
| Chasis impreso, soportes, tornillos | - | necesario |
| Altavoz, HC-SR04, segunda cámara | - | opcionales |
