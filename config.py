import json
import os
import tempfile

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(
    BASE_DIR,
    "config.json"
)


DEFAULT_CONFIG = {

    "model": "ggml-large-v3.bin",

    "language_mode": "AUTO",

    "task_mode": "TRANSCRIBE",

    "microphone": "auto",

    "push_key": "f8",

    "audio": {
        "input_sample_rate": 44100,
        "whisper_sample_rate": 16000,
        "channels": 1
    },

    "threads": 8,

    "gpu_device": 0
}


def load_config():

    if not os.path.exists(CONFIG_FILE):

        save_config(DEFAULT_CONFIG)

        return DEFAULT_CONFIG.copy()

    try:

        with open(
            CONFIG_FILE,
            "r",
            encoding="utf-8"
        ) as f:

            config = json.load(f)

    except (json.JSONDecodeError, OSError) as e:

        print("⚠ Config error:", e)

        print("Using default configuration.")

        return DEFAULT_CONFIG.copy()

    # Add missing settings

    changed = False

    for key, value in DEFAULT_CONFIG.items():

        if key not in config:

            config[key] = value
            changed = True

    if changed:

        save_config(config)

    return config


def save_config(config):

    # Write to a temporary file first.
    # Only replace config.json after the write succeeds.

    config_dir = os.path.dirname(CONFIG_FILE)

    fd, temp_file = tempfile.mkstemp(
        prefix="config_",
        suffix=".tmp",
        dir=config_dir,
        text=True
    )

    try:

        with os.fdopen(
            fd,
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                config,
                f,
                indent=4,
                ensure_ascii=False
            )

            f.write("\n")

            f.flush()

            os.fsync(f.fileno())

        # Replace the original configuration atomically

        os.replace(
            temp_file,
            CONFIG_FILE
        )

    except Exception:

        try:
            os.remove(temp_file)
        except OSError:
            pass

        raise


def get_config_value(key):

    config = load_config()

    keys = key.split(".")

    value = config

    for k in keys:

        if isinstance(value, dict):
            value = value.get(k)

        else:
            return None

    if value is None:

        value = DEFAULT_CONFIG

        for k in keys:

            if isinstance(value, dict):
                value = value.get(k)

            else:
                return None

    return value


def set_config_value(key, value):

    config = load_config()

    config[key] = value

    save_config(config)