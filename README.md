# 🤖 Telegram Subscription Bot

Bot profesional de suscripciones para Telegram, construido con **Python 3** y
**aiogram 3**, con pagos reales mediante **Telegram Stars** (moneda nativa de
Telegram para bienes y servicios digitales).

## Características

- Menú principal con botones inline, interfaz 100% en español.
- Planes **Basic**, **Premium** y **VIP**, con duraciones de 30, 90 y 365 días.
- Pago por **transferencia manual**: el usuario transfiere fuera del bot
  (banco, Yape, Plin, PayPal, etc.), sube el comprobante (foto o PDF) y un
  **administrador aprueba o rechaza** desde Telegram con un botón.
  **No se simula ningún pago**: la suscripción solo se activa cuando un
  admin aprueba el comprobante.
- Activación automática de la suscripción al aprobar el comprobante.
- Control automático de vencimientos y notificaciones de aviso/expiración.
- Cancelación de suscripciones desde el propio bot.
- Base de datos SQLite (vía `aiosqlite`), con historial completo de pagos.
- Protección contra solicitudes duplicadas: un usuario no puede enviar un
  nuevo comprobante mientras tenga uno pendiente de revisión, y un mismo
  comprobante no puede aprobarse dos veces (restricción `UNIQUE`).
- Panel administrativo protegido por ID de Telegram, con estadísticas de
  usuarios, suscripciones activas e ingresos.
- Comandos: `/start`, `/plans`, `/subscribe`, `/status`, `/support`, `/admin`.
- Admin: `/descontar <ID|@usuario> <cantidad> <d|m|a>` descuenta días/meses/años a una suscripción activa (pide confirmación, avisa al usuario y actualiza la app).

## Cuentas familiares (solo admins)

El creador puede crear cuentas **distintas** para su familia. Cada una tiene su
propio plan, sus propios dispositivos y su propio vencimiento en la app, y el
familiar **no necesita Telegram**.

```
/familiar vip 1a Mamá            crea la cuenta (plan, duración, nombre)
/vincular -1 AB12CD              vincula el dispositivo (código de 6 caracteres de la app)
/familia                         lista las cuentas y sus vencimientos
/renovar_familiar -1 1 m         suma tiempo
/borrar_familiar -1              elimina la cuenta (pide confirmación)
```

Cada cuenta usa un ID **negativo** inventado (los de Telegram son siempre positivos).
Los avisos de vencimiento de una cuenta familiar te llegan a ti, indicando de quién es.
No cuentan en las estadísticas de usuarios ni de ingresos (hay una línea aparte).
También funciona `/descontar <ID>` con esos IDs. Usa el mismo Worker (`/bot/link`,
`/bot/sub`): no hay que cambiar nada en Cloudflare, salvo que el Worker rechace
`uid` negativos (en ese caso, avísame).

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
│   ├── states.py         # Estados FSM (esperando comprobante)
│   ├── start.py          # /start y menú principal
│   ├── plans.py          # /plans
│   ├── subscribe.py       # /subscribe + flujo de transferencia manual
│   ├── review.py          # Aprobación/rechazo de comprobantes (admin)
│   ├── status.py          # /status, historial, cancelación
│   ├── support.py         # /support
│   ├── family.py          # cuentas familiares (admin)
│   └── admin.py           # /admin (panel protegido)
├── requirements.txt
├── .env.example
├── runtime.txt
└── README.md
```

---

## 1. Requisitos previos

- Python 3.10 o superior.
- Un bot creado con [@BotFather](https://t.me/BotFather) en Telegram (obtendrás
  un `BOT_TOKEN`).
- Tu ID numérico de Telegram (pídeselo a [@userinfobot](https://t.me/userinfobot))
  para configurarte como administrador. **Este es el ID que recibirá los
  comprobantes de pago para aprobar o rechazar.**
- Tus datos de cobro reales (cuenta bancaria, Yape, Plin, PayPal, etc.) para
  completar la variable `PAYMENT_INSTRUCTIONS` en el `.env`. No se requiere
  ninguna pasarela de pago externa: el cobro ocurre fuera del bot, y el bot
  solo gestiona el comprobante y la activación.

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
4. Elige una duración (30/90/365 días) → el bot muestra el monto a pagar y
   tus datos de transferencia (`PAYMENT_INSTRUCTIONS`), y queda a la espera
   de un comprobante.
5. El usuario realiza la transferencia **por fuera del bot** (app del
   banco, Yape, Plin, PayPal, etc.) y luego envía dentro del chat una
   **foto o un PDF** del comprobante.
6. El bot guarda la solicitud como "pendiente" y la reenvía automáticamente
   a **todos los administradores** configurados en `ADMIN_IDS`, con botones
   "✅ Aprobar" / "❌ Rechazar".
7. Como administrador, revisa el comprobante y pulsa **Aprobar**: en ese
   momento (y solo en ese momento) el bot activa la suscripción
   automáticamente y le avisa al usuario con la fecha de vencimiento. Si
   pulsas **Rechazar**, el usuario recibe un aviso de que su comprobante no
   fue validado.
8. Usa `/status` para ver el estado de tu suscripción, o el botón
   "📄 Mi estado" del menú.
9. Usa `/admin` (solo si tu ID está en `ADMIN_IDS`) para ver estadísticas de
   usuarios, suscripciones activas, ingresos y comprobantes pendientes.

> ⚠️ Nota: el bot nunca activa una suscripción por sí mismo. La única
> forma de activarla es que un administrador pulse "✅ Aprobar" sobre un
> comprobante real. Revisa siempre el comprobante antes de aprobar.

---

## 5. Notas técnicas

- **Nunca se simulan pagos.** La única función que activa una suscripción es
  `cb_review_payment` en `handlers/review.py`, y solo se ejecuta cuando un
  administrador autorizado (`ADMIN_IDS`) pulsa "✅ Aprobar" sobre un
  comprobante real subido por el usuario.
- **Anti-duplicados:** mientras un usuario tenga un comprobante en estado
  `pending`, no puede enviar uno nuevo. Además, la tabla `payments` tiene
  una restricción `UNIQUE` sobre `pending_payment_id`, de modo que, aunque
  dos administradores pulsen "Aprobar" casi al mismo tiempo, solo el
  primero tiene efecto y el segundo recibe un aviso de "ya procesado".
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

- **Precios y planes:** edita el diccionario `PLANS` en `config.py` (ya no
  son Stars, son montos en la moneda que definas con `CURRENCY_LABEL`).
- **Datos de transferencia:** variable `PAYMENT_INSTRUCTIONS` en `.env`
  (banco, cuenta, titular, Yape/Plin/PayPal, etc.).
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
| No me llegan los comprobantes como admin | Tu ID no está en `ADMIN_IDS`, o no iniciaste conversación con el bot | Agrega tu ID y envía `/start` al bot desde tu cuenta de administrador al menos una vez |
| El usuario dice que ya tiene "solicitud pendiente" | Hay un comprobante sin aprobar/rechazar | Revisa `/admin` → Estadísticas, o aprueba/rechaza el comprobante pendiente |
| El bot se detiene al cerrar Termux | Android suspende el proceso | Usa `tmux` + `termux-wake-lock` como se indica arriba |

---

¡Listo! Tu bot de suscripciones ya está preparado para operar 24/7, aceptar
pagos reales con Telegram Stars y gestionar automáticamente todo el ciclo de
vida de las suscripciones de tus usuarios.
