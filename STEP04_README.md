# Step 04 configuration recovery
Extract into the existing repository root only after backing up any existing .env.example.
This package contains no live credentials and does not replace .env, .gitignore or requirements.txt.
Run python -m app.config, python -m pytest tests/test_config.py -q and python -m pip check.
Optional direct PostgreSQL URL and Twilio API key pair may be left blank. Set DEMO_MODE=true.
Use a random SESSION_SECRET of at least 32 characters. SecretStr values must be explicitly
unwrapped with get_secret_value() when initializing provider clients. Never log those values.
The validator checks local syntax and configuration, not network connectivity or demo behavior.
The tests use synthetic credentials and do not call external services.
