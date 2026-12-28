"""Load and validate local configuration without printing credentials."""
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", env_ignore_empty=True,
        extra="ignore", hide_input_in_errors=True,
    )

    database_url: SecretStr = Field(repr=False)
    direct_database_url: SecretStr | None = Field(default=None, repr=False)
    gemini_api_key: SecretStr = Field(repr=False)
    gemini_model: str = Field(repr=False)
    twilio_account_sid: str = Field(repr=False)
    twilio_auth_token: SecretStr = Field(repr=False)
    twilio_api_key_sid: str | None = Field(default=None, repr=False)
    twilio_api_key_secret: SecretStr | None = Field(default=None, repr=False)
    twilio_number: str = Field(repr=False)
    public_base_url: str = Field(repr=False)
    session_secret: SecretStr = Field(repr=False)
    demo_mode: bool = True

    @field_validator("database_url", "direct_database_url")
    @classmethod
    def validate_database_url(cls, value):
        if value is None:
            return None
        parsed = urlsplit(value.get_secret_value())
        if parsed.scheme not in {"postgresql", "postgres", "postgresql+psycopg", "postgresql+asyncpg", "postgresql+psycopg2"} or not parsed.hostname or not parsed.path.strip("/"):
            raise ValueError("Invalid PostgreSQL connection URL")
        return value

    @field_validator("gemini_api_key", "twilio_auth_token", "twilio_api_key_secret")
    @classmethod
    def validate_secret(cls, value):
        if value is not None and not value.get_secret_value().strip():
            raise ValueError("Secret must not be blank")
        return value

    @field_validator("gemini_model")
    @classmethod
    def validate_model(cls, value):
        if not value.strip():
            raise ValueError("Gemini model must not be blank")
        return value.strip()

    @field_validator("twilio_account_sid", "twilio_api_key_sid")
    @classmethod
    def validate_sid(cls, value, info):
        if value is None:
            return None
        import re
        prefix = "AC" if info.field_name == "twilio_account_sid" else "SK"
        if not re.fullmatch(prefix + r"[0-9a-fA-F]{32}", value):
            raise ValueError("Invalid Twilio SID format")
        return value

    @field_validator("twilio_number")
    @classmethod
    def validate_number(cls, value):
        import re
        if not re.fullmatch(r"\+[1-9][0-9]{1,14}", value):
            raise ValueError("Expected E.164 phone number")
        return value

    @field_validator("public_base_url")
    @classmethod
    def validate_public_url(cls, value):
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Expected HTTP or HTTPS base URL without credentials, query or fragment")
        return value.rstrip("/")

    @field_validator("session_secret")
    @classmethod
    def validate_session_secret(cls, value):
        if len(value.get_secret_value().strip()) < 32:
            raise ValueError("Session secret must have at least 32 characters")
        return value

    @model_validator(mode="after")
    def validate_environment(self):
        if (self.twilio_api_key_sid is None) != (self.twilio_api_key_secret is None):
            raise ValueError("Twilio API key SID and secret must be supplied together")
        if not self.demo_mode and urlsplit(self.public_base_url).scheme != "https":
            raise ValueError("Non-demo mode requires an HTTPS base URL")
        return self


def get_settings() -> Settings:
    return Settings()


def main() -> int:
    try:
        settings = get_settings()
    except ValidationError as exc:
        allowed = set(Settings.model_fields)
        names = sorted({
            str(error["loc"][0]).upper()
            for error in exc.errors(include_input=False, include_context=False, include_url=False)
            if error["loc"] and error["loc"][0] in allowed
        })
        print("CONFIGURATION CHECK FAIL")
        if names:
            print("Check setting(s): " + ", ".join(names))
        else:
            print("Check API key pairing and environment requirements.")
        return 1
    except Exception:
        # Parsing failures may contain sensitive data; never print their details.
        print("CONFIGURATION CHECK FAIL")
        print("Unable to read settings.")
        return 1
    print("CONFIGURATION CHECK PASS")
    print("DEMO_MODE=" + str(settings.demo_mode).lower())
    print("Sensitive configuration values omitted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
