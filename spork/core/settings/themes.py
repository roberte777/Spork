from pydantic_settings import BaseSettings, SettingsConfigDict


class Theme(BaseSettings):
    light_primary: str = "#BF4563"
    light_accent: str = "#A75721"
    light_secondary: str = "#547857"
    light_success: str = "#3E7C5A"
    light_info: str = "#6D62B5"
    light_warning: str = "#9E5C00"
    light_error: str = "#C23B3B"

    dark_primary: str = "#F291A8"
    dark_accent: str = "#EBA869"
    dark_secondary: str = "#A9CBA4"
    dark_success: str = "#8FCBA5"
    dark_info: str = "#B5ADEA"
    dark_warning: str = "#F0BD6A"
    dark_error: str = "#F08A85"
    model_config = SettingsConfigDict(env_prefix="theme_", extra="allow")
