# 🤖 Telegram Subscription Bot

Bot profesional de suscripciones para Telegram, construido con **Python 3** y
**aiogram 3**, con pagos reales mediante **Telegram Stars** (moneda nativa de
Telegram para bienes y servicios digitales).

## Características

- Menú principal con botones inline, interfaz 100% en español.
- Planes **Basic**, **Premium** y **VIP**, con duraciones de 30, 90 y 365 días.
- Pagos con **Telegram Stars**, verificados exclusivamente mediante los
  eventos oficiales de Telegram (`pre_checkout_query` y `successful_payment`).
  **No se simula ningún pago.**
- Activación automática de la suscripción al confirmarse el pago.
- Control automático de vencimientos y notificaciones de aviso/expiración.
- Cancelación de suscripciones desde el propio bot.
- Base de datos SQLite (vía `aiosqlite`), con historial completo de pagos.
- Protección contra pagos duplicados (restricción `UNIQUE` sobre el ID de
  cargo de Telegram).
- Panel administrativo protegido por ID de Telegram, con estadísticas de
  usuarios, suscripciones activas e ingresos.
- Comandos: `/start`, `/plans`, `/subscribe`, `/status`, `/support`, `/admin`.

## Estructura del proyecto

```
telegram_subscription_bot/
├── main.py              # Punto de entrada (arranca el bot)
├── config.py            # Configuración, variables de entorno y planes
├── database.py          # Capa de datos SQLite (aiosqlite)
├── keyboards.py          # Teclados inline
├── texts.py              # Textos en español
├── scheduler.py          # Control de vencimientos y notificaciones
├── handlers/
│   ├── __init__.py       # Registro de routers
│   ├── start.py          # /start y menú principal
│   ├── plans.py          # /plans
│   ├── payments.py        # /subscribe + lógica de pagos con Stars
│   ├── status.py          # /status, historial, cancelación
│   ├── support.py         # /support
│   └── admin.py           # /admin (panel protegido)
├── requirements.txt
├── .env.example
└── README.md
```

---

## 1. Requisitos previos

- Python 3.10 o superior.
- Un bot creado con [@BotFather](https://t.me/BotFather) en Telegram (obtendrás
  un `BOT_TOKEN`).
- Tu ID numérico de Telegram (pídeselo a [@userinfobot](https://t.me/userinfobot))
  para configurarte como administrador.
- Para cobrar con Telegram Stars, Telegram ya lo tiene habilitado de forma
  nativa para bienes y servicios digitales; **no necesitas una pasarela de
  pago externa ni un `provider_token`** (se deja vacío intencionalmente en
  el código, tal como exige la API de Telegram para Stars).

---

## 2. Instalación en un servidor Linux / PC (recomendado para producción)

```bash
# 1. Clona o copia la carpeta del proyecto
cd telegram_subscription_bot

# 2. Crea un entorno virtual
python3 -m venv venv
source venv/bin/activate

# 3. Instala las dependencias
pip install -r requirements.txt

# 4. Configura las variables de entorno
cp .env.example .env
nano .env   # completa BOT_TOKEN, ADMIN_IDS, etc.

# 5. Ejecuta el bot
python main.py
```

Para mantenerlo corriendo 24/7 en un VPS, usa `systemd`, `tmux`, `screen` o
`pm2`. Ejemplo rápido con `tmux`:

```bash
tmux new -s subsbot
source venv/bin/activate
python main.py
# Ctrl+B luego D para salir sin detener el proceso
```

Ejemplo de servicio `systemd` (`/etc/systemd/system/subsbot.service`):

```ini
[Unit]
Description=Telegram Subscription Bot
After=network.target

[Service]
WorkingDirectory=/ruta/a/telegram_subscription_bot
ExecStart=/ruta/a/telegram_subscription_bot/venv/bin/python main.py
Restart=always
RestartSec=5
EnvironmentFile=/ruta/a/telegram_subscription_bot/.env

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable subsbot
sudo systemctl start subsbot
sudo systemctl status subsbot
```

---

## 3. Instalación y ejecución en Android con Termux

Termux permite correr el bot directamente desde tu teléfono Android.

### Paso a paso

1. **Instala Termux** desde F-Droid (recomendado) o Google Play.

2. **Actualiza paquetes e instala Python:**

   ```bash
   pkg update && pkg upgrade -y
   pkg install python git -y
   ```

3. **Copia el proyecto a tu teléfono.** Puedes:
   - Transferir la carpeta `telegram_subscription_bot` por cable/USB o
     almacenamiento compartido, o
   - Subirla a un repositorio Git privado y clonarla:
     ```bash
     git clone <URL_DE_TU_REPOSITORIO>
     ```

4. **Entra a la carpeta del proyecto:**

   ```bash
   cd telegram_subscription_bot
   ```

5. **Instala las dependencias de Python:**

   ```bash
   pip install -r requirements.txt
   ```

   > Si `aiosqlite` o `aiogram` fallan al compilar alguna dependencia nativa,
   > instala primero las herramientas de compilación:
   > `pkg install clang make rust -y`

6. **Configura las variables de entorno:**

   ```bash
   cp .env.example .env
   nano .env
   ```

   Completa `BOT_TOKEN` y `ADMIN_IDS` con tus datos reales, guarda con
   `Ctrl+O`, `Enter`, y sal con `Ctrl+X`.

7. **Ejecuta el bot:**

   ```bash
   python main.py
   ```

   Deberías ver en consola:
   ```
   Base de datos inicializada.
   Bot iniciado. Esperando actualizaciones (polling)...
   ```

8. **Mantener el bot corriendo en segundo plano en Termux:**

   Termux detiene los procesos si cierras la app o el teléfono entra en
   reposo profundo. Para evitarlo:

   ```bash
   pkg install termux-services tmux -y
   termux-wake-lock          # evita que Android suspenda la sesión
   tmux new -s subsbot
   python main.py
   # Ctrl+B luego D para dejarlo corriendo en segundo plano
   ```

   Para volver a ver la consola más tarde: `tmux attach -t subsbot`.

   También puedes instalar la app **Termux:Boot** y **Termux:Widget** para
   automatizar el arranque del bot cuando reinicies el teléfono.

---

## 4. Probar el bot (desde Android o cualquier dispositivo)

1. Abre Telegram y busca tu bot por su `@username`.
2. Envía `/start` → deberías ver el mensaje de bienvenida y el menú inline.
3. Envía `/plans` o toca "💼 Ver planes" → elige un plan (Basic/Premium/VIP).
4. Elige una duración (30/90/365 días) → Telegram mostrará una factura nativa
   para pagar con **Telegram Stars** (necesitas tener Stars en tu cuenta;
   Telegram permite comprarlas directamente desde la app oficial).
5. Completa el pago desde la app oficial de Telegram (Termux/el bot no
   necesita hacer nada más: Telegram se encarga del cobro).
6. Al confirmarse el pago, el bot recibe automáticamente el evento
   `successful_payment`, activa la suscripción y te responde con la
   confirmación, fecha de vencimiento e ID de transacción.
7. Usa `/status` para ver el estado de tu suscripción, o el botón
   "📄 Mi estado" del menú.
8. Usa `/admin` (solo si tu ID está en `ADMIN_IDS`) para ver estadísticas de
   usuarios, suscripciones activas e ingresos.

> ⚠️ Nota: para probar pagos reales necesitas Telegram Stars auténticas.
> Telegram no ofrece un "modo sandbox" público para Stars en bots normales;
> cualquier pago que proceses será un cargo real a la cuenta del pagador.

---

## 5. Notas técnicas

- **Nunca se simulan pagos.** La única función que activa una suscripción es
  `process_successful_payment` en `handlers/payments.py`, que solo se
  ejecuta ante un evento `message.successful_payment` genuino enviado por
  los servidores de Telegram.
- **Anti-duplicados:** la tabla `payments` tiene una restricción `UNIQUE` en
  `telegram_charge_id`. Si por cualquier motivo Telegram reenvía el mismo
  evento de pago, el bot lo detecta y no activa una segunda suscripción ni
  duplica el ingreso en las estadísticas.
- **Acumulación de tiempo:** si un usuario renueva antes de que venza su
  suscripción actual, los días se acumulan a partir de la fecha de
  vencimiento vigente, en lugar de perderse.
- **Scheduler:** `scheduler.py` corre en segundo plano cada
  `CHECK_INTERVAL_MINUTES` (por defecto 60) revisando suscripciones a punto
  de vencer y vencidas, notificando y actualizando su estado automáticamente.
- **Seguridad:** todos los secretos (token del bot, IDs de administrador)
  se leen desde variables de entorno (`.env`), nunca se incluyen en el
  código fuente.

---

## 6. Personalización rápida

- **Precios y planes:** edita el diccionario `PLANS` en `config.py`.
- **Textos del bot:** edita `texts.py`.
- **Frecuencia de revisión de vencimientos:** variable
  `CHECK_INTERVAL_MINUTES` en `.env`.
- **Días de aviso previo al vencimiento:** variable `EXPIRY_WARNING_DAYS`
  en `.env`.

---

## 7. Solución de problemas

| Problema | Causa probable | Solución |
|---|---|---|
| `RuntimeError: Falta la variable de entorno...` | No configuraste `.env` | Copia `.env.example` a `.env` y complétalo |
| El bot no responde | Token inválido o bot detenido | Verifica `BOT_TOKEN` y que `python main.py` siga corriendo |
| `/admin` dice "no autorizado" | Tu ID no está en `ADMIN_IDS` | Agrega tu ID numérico (no tu @usuario) en `.env` |
| No aparece el botón de pago | Tu cuenta de Telegram no tiene Stars o tu región no lo soporta aún | Verifica disponibilidad de Stars en tu versión de Telegram |
| El bot se detiene al cerrar Termux | Android suspende el proceso | Usa `tmux` + `termux-wake-lock` como se indica arriba |

---

¡Listo! Tu bot de suscripciones ya está preparado para operar 24/7, aceptar
pagos reales con Telegram Stars y gestionar automáticamente todo el ciclo de
vida de las suscripciones de tus usuarios.
