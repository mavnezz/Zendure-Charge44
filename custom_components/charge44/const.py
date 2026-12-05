from __future__ import annotations

DOMAIN = "charge44"

CONF_ZENDURE_SN = "zendure_sn"
CONF_ZENDURE_BATTERY_SNS = "zendure_battery_sns"
CONF_SHELLY_ID = "shelly_id"
CONF_TIBBER_TOKEN = "tibber_token"
CONF_TIBBER_HOME_ID = "tibber_home_id"
CONF_FORECAST_ENTITY = "forecast_entity"
CONF_FORECAST_TOMORROW_ENTITY = "forecast_tomorrow_entity"
CONF_TARIFF = "tariff"
CONF_FIXED_PRICE = "fixed_price"  # ct/kWh, with TARIFF_FIXED

TARIFF_TIBBER = "tibber"  # dynamic prices from the Tibber API
TARIFF_FIXED = "fixed"  # one price around the clock

# Zendure topic patterns (state topics; append "/set" for commands)
TOPIC_ZENDURE_SENSOR = "Zendure/sensor/{sn}/{prop}"
TOPIC_ZENDURE_NUMBER = "Zendure/number/{sn}/{prop}"
TOPIC_ZENDURE_SELECT = "Zendure/select/{sn}/{prop}"
TOPIC_ZENDURE_WRITE = "Zendure/{kind}/{sn}/{prop}/set"

# Shelly Pro 3EM publishes a NotifyStatus JSON to this topic ~every 5s
TOPIC_SHELLY_RPC = "{shelly_id}/events/rpc"

# Zendure properties we track
ZENDURE_SENSORS = (
    "electricLevel",
    "outputHomePower",
    "solarInputPower",
    "packInputPower",
    "outputPackPower",
    "gridInputPower",
    "hyperTmp",
    "packState",
    "packNum",
)
ZENDURE_NUMBERS = ("outputLimit", "inverseMaxPower")
ZENDURE_SELECTS = ("acMode",)

# Hardware / regulation defaults
DEFAULT_MAX_OUTPUT = 800       # W, Zendure 800 Pro hardware ceiling
DEFAULT_GRID_BIAS = 0          # W, target net grid flow (positive = allow import)
DEFAULT_MIN_SOC = 10           # %, stop discharging below this
DEFAULT_KP = 0.5               # P-controller gain
DEFAULT_DEADZONE = 5           # W, don't republish changes smaller than this
MIN_PUBLISH_INTERVAL = 3.0     # s, rate limit between outputLimit writes
HEARTBEAT_INTERVAL = 45.0      # s, re-publish the standing outputLimit even when
                               # unchanged — a Zendure that silently drops to
                               # standby needs a fresh command edge to wake up,
                               # and the deadzone otherwise makes us go silent
STALE_GRID_AFTER = 15.0        # s, pause regulation if no fresh Shelly reading
SAFETY_TICK_INTERVAL = 10.0    # s, how often to check for Shelly silence
ACMODE_RETRY_INTERVAL = 10.0   # s, min gap between acMode writes — gives the
                               # device time to echo a mode change before the
                               # self-heal treats it as stuck
DEFAULT_FALLBACK_DISCHARGE = 0  # W, outputLimit when Shelly stops reporting

# Grid-charge / optimizer defaults
DEFAULT_TARGET_SOC = 80                   # stop charging when SOC reaches this
TARGET_SOC_MIN = 51                       # %, floor for SOC Max — keeps it above SOC Min (max 50)
DEFAULT_CHARGE_POWER = 1000               # inputLimit (W) during a grid charge — Zendure clamps to App's "On-grid Input Mode" value
DEFAULT_EFFICIENCY = 85                   # % conversion round trip until it can be measured
EFFICIENCY_CEILING = 0.95                 # cells + inverter can't do better
EFFICIENCY_WINDOW_DAYS = 28               # days of statistics the conversion round trip is measured over
DEFAULT_STANDBY_W = 30.0                  # W, SOC drop of a parked battery until the standby meter has 2 windows
STANDBY_FLOOR_BELOW_MIN = 2               # %, the plan must not let standby drain the battery below SOC Min - N
OPTIMIZER_STEP_WH = 20.0                  # Wh, stored-energy resolution of the optimizer
REPLAN_SOC_DELTA = 3                      # %, SOC drift from the plan's assumption that triggers a re-plan
STANDBY_IDLE_W = 5.0                      # W, below this every flow counts as idle for the standby meter
LOAD_SEED_DAYS = 28                       # days of recorder statistics that seed the weekday load profile
STORE_VERSION = 1                         # .storage/charge44.<entry_id>: learned data that statistics can't rebuild
STORE_SAVE_DELAY = 60                     # s, batch writes after a learned hour
RESERVE_TRIGGER_BELOW = 3                 # %, SOC this far below SOC Min → grid top-up regardless of price
RESERVE_TARGET_ABOVE = 3                  # %, ...until SOC is this far above SOC Min
CHARGE_STALL_W = 100                      # W, battery charge power that counts as "actually charging"
CHARGE_STALL_AFTER = 300                  # s, Input mode confirmed but below CHARGE_STALL_W this long → stalled
CHARGE_STALL_SOC_MARGIN = 5               # %, don't judge the last N % below target (charge tapers there)
DEFAULT_BATTERY_CAPACITY = 1.92           # kWh (1 × AB2000X)
DEFAULT_TEMP_LOW = 5.0                    # °C, pause below
DEFAULT_TEMP_HIGH = 45.0                  # °C, pause above
DRIFT_TOLERANCE_W = 15                    # W, allowed gap between commanded and observed outputLimit
DRIFT_WARN_THRESHOLD = 3                  # consecutive mismatches before health degrades
TIBBER_POLL_INTERVAL = 900                # s (15 min)
TIBBER_TIMEOUT = 20                       # s, per Tibber API request
TIBBER_STALE_AFTER = 3600                 # s, health flags tibber_offline past this without a good fetch

# Event names fired on the HA event bus
EVENT_CHEAP_CHARGE_STARTED = f"{DOMAIN}_cheap_charge_started"
EVENT_CHEAP_CHARGE_ENDED = f"{DOMAIN}_cheap_charge_ended"
EVENT_TEMPERATURE_GUARD = f"{DOMAIN}_temperature_guard"
EVENT_DRIFT_DETECTED = f"{DOMAIN}_drift_detected"
EVENT_CHARGE_STALLED = f"{DOMAIN}_charge_stalled"

# Service names
SERVICE_FORCE_CHARGE = "force_charge"
SERVICE_STOP_CHARGE = "stop_charge"
SERVICE_SET_TARGET_SOC = "set_target_soc"
SERVICE_REFRESH_PRICES = "refresh_prices"

# Tibber API
TIBBER_API_ENDPOINT = "https://api.tibber.com/v1-beta/gql"

# Zendure command values
AC_MODE_OUTPUT = "Output mode"
AC_MODE_INPUT = "Input mode"

SIGNAL_UPDATE = f"{DOMAIN}_update"
