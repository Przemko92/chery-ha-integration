"""Constants for the Chery Europe integration."""

from datetime import timedelta

# Base component constants
NAME = "Chery Europe"
DOMAIN = "chery_europe"
DOMAIN_DATA = f"{DOMAIN}_data"
VERSION = "0.7.0b5"
ISSUE_URL = "https://github.com/Przemko92/chery-ha-integration/issues"

# Platforms
SENSOR = "sensor"
BINARY_SENSOR = "binary_sensor"
SWITCH = "switch"
LOCK = "lock"
CLIMATE = "climate"
TIME = "time"
NUMBER = "number"
COVER = "cover"
DEVICE_TRACKER = "device_tracker"
BUTTON = "button"
SELECT = "select"
PLATFORMS = [
    SENSOR,
    BINARY_SENSOR,
    SWITCH,
    LOCK,
    CLIMATE,
    TIME,
    NUMBER,
    COVER,
    DEVICE_TRACKER,
    BUTTON,
    SELECT,
]

# Services
SERVICE_SEND_COMMAND = "send_command"
SERVICE_SET_SCHEDULED_CHARGING = "set_scheduled_charging"
SERVICE_SET_PREPARE_PLAN = "set_prepare_plan"
SERVICE_CANCEL_PREPARE_PLAN = "cancel_prepare_plan"
SERVICE_LIST_PREPARE_PLANS = "list_prepare_plans"
SERVICE_GET_MESSAGES = "get_messages"
ATTR_PAGE = "page"
ATTR_PAGE_SIZE = "page_size"
ATTR_UNREAD_ONLY = "unread_only"
ATTR_VIN = "vin"
ATTR_COMMAND_ID = "command_id"
ATTR_PIN = "pin"
ATTR_START_TIME = "start_time"
ATTR_DURATION_HOURS = "duration_hours"
#: airControl "times" — climate runtime in minutes (5, 10 or 15).
ATTR_AIR_DURATION = "duration"
ATTR_ENABLED = "enabled"
ATTR_PLAN_ID = "plan_id"
ATTR_PLAN_NAME = "plan_name"
ATTR_TRAVEL_TIME = "travel_time"
ATTR_REPEAT = "repeat"
ATTR_DAYS = "days"
ATTR_TEMPERATURE = "temperature"
ATTR_BATTERY_HEAT = "battery_heat"
ATTR_STEERING_WHEEL_HEAT = "steering_wheel_heat"
ATTR_DRIVER_SEAT_HEAT = "driver_seat_heat"
ATTR_FRONT_DEFROST = "front_defrost"
ATTR_REAR_DEFROST = "rear_defrost"
ATTR_DRY_RUN = "dry_run"

# Configuration and options
CONF_LOGIN = "login"
CONF_CODE = "code"
CONF_ACCESS_TOKEN = "access_token"
CONF_REFRESH_TOKEN = "refresh_token"
CONF_EXPIRES_IN = "expires_in"
CONF_TOKEN_OBTAINED_AT = "token_obtained_at"
CONF_BASE_URL = "base_url"
CONF_CLIENT_ID = "client_id"
CONF_CLIENT_SECRET = "client_secret"
CONF_DEVICE_ID = "device_id"
CONF_PIN = "pin"
CONF_PIN_CONFIRM = "pin_confirm"
CONF_ASK_FOR_PIN = "ask_for_pin"
CONF_POLL_NORMAL = "poll_normal_min"
CONF_POLL_CHARGING = "poll_charging_min"
CONF_POLL_HV = "poll_hv_min"
# SMS login (optional alternative to email). When phone is set, OTP uses sendSmsCode
# and the OAuth grant is grant_type=mobile (same legend BFF pattern as Omoda).
CONF_PHONE = "phone"
CONF_AREA_CODE = "area_code"
CONF_LOGIN_METHOD = "login_method"
# VINs chosen during setup when the account has more than one vehicle.
CONF_VINS = "vins"
LOGIN_METHOD_EMAIL = "email"
LOGIN_METHOD_SMS = "sms"
DEFAULT_AREA_CODE = "48"

DEFAULT_POLL_NORMAL_MIN = 15
DEFAULT_POLL_CHARGING_MIN = 2
DEFAULT_POLL_HV_MIN = 1
REFRESH_HV_WAIT_SECONDS = 25
# Seconds to wait between post-command polls. First delay is 5s so optimistic
# entity state (locks, covers, climate) is not overwritten by stale telemetry.
POST_COMMAND_REFRESH_DELAYS = (5, 10, 20)
# Same vehicle command (lock, climate, ...) is not sent more often than this.
COMMAND_MIN_INTERVAL_SECONDS = 5
# The car executes ONE command at a time: a command that arrives while the
# previous one is still running comes back as A00082 and is not executed, so
# the same command is retried after these pauses before the entity fails.
COMMAND_BUSY_CODE = "A00082"
COMMAND_BUSY_RETRY_DELAYS = (6, 10)
# Wake/locate only makes the car answer: it is not a control write, so it must
# not clear the last refusal shown by the diagnostics entities.
NON_CONTROL_COMMAND_IDS = frozenset({"ve_1209"})
# What the diagnostics error entities read when the last command went through.
NO_COMMAND_ERROR = "brak"
STATUS_MAX_LEN = 255

# Login identity prefix used by the legend BFF email/SMS OTP grant.
LOGIN_MODULE = "APP-LOGIN"
LOGIN_EMAIL_PREFIX = f"{LOGIN_MODULE}@"
LOGIN_MOBILE_PREFIX = f"{LOGIN_MODULE}@"

# Identity header constants (from chery.txt app capture)
HEADER_AGENT = "android"
HEADER_VERSION = "1.0.6"
HEADER_DEPT_ID = "48"
HEADER_TENANT_ID = "300001"
HEADER_TENANT_CODE = "300001"
HEADER_CLIENT_TOC = "Y"
HEADER_CONTENT_TYPE = "application/json; charset=UTF-8"
HEADER_FORM_CONTENT_TYPE = "application/x-www-form-urlencoded"
HEADER_NONCE = "chery_legend_h5"

# OAuth2 request headers (from the real app capture).
HEADER_ACCEPT = "application/json, text/plain, */*"
HEADER_ACCEPT_LANGUAGE = "pl-PL"
HEADER_ACCEPT_ENCODING = "gzip, deflate"

# OAuth2 Basic auth credential for the "legend" BFF (base64 of "legendApp:legendApp").
# Used for the /api/auth/oauth2/token form-urlencoded login and refresh requests.
HEADER_BASIC_AUTH = "Basic bGVnZW5kQXBwOmxlZ2VuZEFwcA=="

DEFAULT_BASE_URL = "https://eu-chery.cheryinternational.com"
DEFAULT_LOGIN_ENDPOINT = "/api/auth/oauth2/token"
# v3 (used by the mobile app) expects Aliyun captchaVerification tokens.
# v2 accepts AJ-Captcha tokens from ``/api/code/create`` (same as Omoda).
DEFAULT_SEND_MAIL_CODE_ENDPOINT = "/api/marketing/v2/app/code/sendMailCode"
# sendSmsCode sits behind Aliyun WAF (TLS fingerprint filter); see tls_client.py.
DEFAULT_SEND_SMS_CODE_ENDPOINT = "/api/marketing/v2/app/code/sendSmsCode"
DEFAULT_CHANNEL_ID = 5
API_TSP_LOGIN_PATH = "/api/tsp/v1/app/auth/login"
API_VMC_QUERY_LIST_PATH = "/api/tsp/v1/app/vmc/queryList"
API_VMC_SET_VEC_DEFAULT_PATH = "/api/tsp/v1/app/vmc/setVecDefault"
API_VMC_QUERY_AUTHORITY_PATH = "/api/tsp/v1/app/vmc/queryVehicleAuthority"
API_CPM_CHECK_PASSWORD_PATH = "/api/tsp/v1/app/cpm/checkPassword"
API_VAC_ADD_PATH = "/api/tsp/v1/app/vac/add"
DEFAULT_TSP_HOST = "https://tspconsole-eu.cheryinternational.com"
API_REALTIME_PATH = "/asr/manager/realtime"
API_QUERY_LOCATION_PATH = "/asc/vehicleControl/queryVehicleLocation"
API_CHARGE_APPOINT_QUERY_PATH = "/asd/chargeAppointManage/chargeAppointQuery"
# Scheduled cabin/battery preparation (the app's "travel appointment").
# The departure plan the app shows is read from /asd/travelManage/travelQuery.
# Verified live on 2026-11-24: it answers 200 with
# {"code":"000000","body":{"appointmentTravelSetVOS":[{"travelTime":475,
# "travelDate":[1..7],"switcher":1,"id":452903971}],"mainSwitcher":"1",...}}
# while /asd/prepareManage/prepareQuery answers {"preparePlans": []} on the same
# car, so prepareQuery is a different feature and only a fallback here.
# The write handler is /asc/vehicleControl/appointmentTravel - a POST sweep of
# the neighbouring names (travelAppointControl, setTravelAppointControl,
# prepareControl, prepareControlSetSingle, ...) all came back 404 while
# appointmentTravel answered 200 like chargeAppointControl does.
API_TRAVEL_APPOINT_QUERY_PATH = "/asd/travelManage/travelQuery"
API_TRAVEL_APPOINT_QUERY_FALLBACKS = (
    "/asd/travelManage/travelQuery",
    "/asd/prepareManage/prepareQuery",
)
TRAVEL_APPOINT_ENDPOINT = "appointmentTravel"
API_TRAVEL_APPOINT_CONTROL_PATHS: tuple[str, ...] = (
    "/asc/vehicleControl/appointmentTravel",
    "/asd/prepareManage/appointmentTravel",
)
# Preparation plans are read at most this often, whatever the poll interval,
# so a 1-minute HV poll does not multiply the API calls.
PREPARE_POLL_INTERVAL = timedelta(minutes=60)
# Close to a departure the plan is re-read more often: the app and the cloud can
# change the plan shortly before it runs, and a stale plan would make Home
# Assistant show (and act on) the wrong hour. Outside this window the normal
# interval above applies.
PREPARE_POLL_NEAR_INTERVAL = timedelta(minutes=15)
PREPARE_NEAR_WINDOW = timedelta(hours=3)
# A plan written to the car must survive the first travelQuery answers: the
# cloud accepts ``travelManage`` immediately, but the vehicle applies it only
# after it wakes, so an early read still reports the old plan and would put the
# previous time back in Home Assistant. Plans written by us are protected from
# being overwritten for this long.
PREPARE_WRITE_GUARD = timedelta(seconds=120)
# Wake request before a plan write: how long to wait for the car to report
# online, and how often to look while waiting.
WAKE_WAIT_SECONDS = 45
WAKE_POLL_SECONDS = 5
# Vehicle message inbox (message centre).  The path carries the service name
# (``message``) instead of ``tsp``; the app reads it with a POST body of
# ``{"pageNo": n, "pageSize": n}``.
API_MESSAGES_PAGING_PATH = "/api/message/v1/message/inbox/inboxs/C/pagingToC"
API_MESSAGES_UNREAD_PATH = "/api/message/v1/message/inbox/inboxs/C/getUnread"
API_MESSAGES_UPDATE_READ_PATH = (
    "/api/message/v1/message/inbox/inboxs/C/updateStatusToRead"
)
DEFAULT_MESSAGES_PAGE_SIZE = 10
# The inbox costs one extra request pair, so it is read at most this often even
# when the vehicle itself is polled every minute.
MESSAGES_POLL_INTERVAL = timedelta(minutes=30)
# The first run imports the whole inbox once; the endpoint honours large pages,
# so 563 messages cost three requests (page size 200) instead of 57.
MESSAGES_BACKFILL_PAGE_SIZE = 200
MESSAGES_BACKFILL_MAX_PAGES = 50
# Later polls only read the newest page and merge it into the stored history.
MESSAGES_POLL_PAGE_SIZE = 50
MESSAGES_HISTORY_LIMIT = 2000
# Reading a message in the phone app flips its flag in the cloud, so the
# locally counted unread number drifts; a contradicting ``getUnread`` answer
# triggers one full rescan, at most this often.
MESSAGES_RESCAN_INTERVAL = timedelta(hours=1)
MESSAGES_STORE_VERSION = 1
MESSAGES_STORE_KEY = f"{DOMAIN}.messages.{{entry_id}}"
# Full history on disk, for reading older messages outside the entity state.
MESSAGES_EXPORT_FILENAME = "chery_messages.json"
# Attributes must stay well under the 16 KiB recorder limit, hence the caps.
MESSAGES_ATTRIBUTE_ITEMS = 10
MESSAGES_CONTENT_ITEMS = 10
# The text sensor keeps the newest messages as one line each; the attribute payload must
# stay well below the 16 KiB recorder limit for the whole state object.
MESSAGES_HISTORY_ITEMS = 200
MESSAGES_HISTORY_CHARS = 9000
API_THEFT_QUERY_PATH = "/act/theftAlarm/querySwitch"
API_THEFT_SET_PATH = "/act/theftAlarm/setSwitch"
TSP_CODE_OK = "000000"
TSP_CODE_ASLEEP = "A07900"
DEFAULT_USER_AGENT = "CheryEurope/1.0.4 Flutter/Dio"

# Bootstrap endpoint discovered from the decompiled app. The app calls this
# unauthenticated endpoint first to learn the active TSP domain, OAuth client
# credentials, tenant and channel before any login/API request.
DEFAULT_ENV_URL = (
    "https://eu-chery.cheryinternational.com/api/tsp/v1/app/env/defaultEnv"
)

# Defaults
DEFAULT_SCAN_INTERVAL = timedelta(minutes=15)
HV_POLL_INTERVAL = timedelta(seconds=60)
CHARGING_POLL_INTERVAL = timedelta(seconds=120)
DRIVE_WATCH_INTERVAL = timedelta(seconds=180)
# Session keep-alive: Chery access tokens last ~12h (expires_in=43200) and the
# refresh_token rotates on every use. Periodic proactive refresh keeps the
# session alive across HA reloads without forcing a new OTP.
DEFAULT_SESSION_KEEPALIVE = timedelta(seconds=900)
TOKEN_REFRESH_QUOTA = 0.8
DEFAULT_TOKEN_EXPIRES_IN = 43200
DEFAULT_MQTT_HOST = "tspemqx-app-eu.cheryinternational.com"
DEFAULT_MQTT_PORT = 8083
MQTT_PASSWORD_SEED = "fa89db3abe8045919d70c6ed3cc65bc5"

STARTUP_MESSAGE = f"""
-------------------------------------------------------------------
{NAME}
Version: {VERSION}
This is a custom integration!
If you have any issues with this you need to open an issue here:
{ISSUE_URL}
-------------------------------------------------------------------
"""
