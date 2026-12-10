from spork.schema._spork import SporkModel


class AppStatistics(SporkModel):
    total_recipes: int
    total_users: int
    total_households: int
    total_groups: int
    uncategorized_recipes: int
    untagged_recipes: int


class AppInfo(SporkModel):
    production: bool
    version: str
    allow_signup: bool
    allow_password_login: bool
    default_group_slug: str | None = None
    default_household_slug: str | None = None
    enable_oidc: bool
    oidc_redirect: bool
    oidc_provider_name: str
    enable_reverse_proxy_auth: bool
    token_time: int
    allowed_iframe_hosts: list[str] = []
    branding_name: str = "Spork"
    branding_logo_url: str | None = None
    mcp_url: str | None
    """
    Where MCP clients connect: `/mcp` at the root of BASE_URL. None when BASE_URL is empty or the default, so the
    frontend uses the address the browser reached Spork at instead.
    """
    mcp_oauth_available: bool
    """Whether clients can sign in with OAuth; without it, /mcp accepts API tokens only"""


class AppTheme(SporkModel):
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


class AppStartupInfo(SporkModel):
    is_first_login: bool
    """
    The applications best guess that a user hasn't logged in. Currently, it really
    on indicates that the 'changeme@example.com' user is still in the database. Once
    it is removed, this will always return False.
    """


class AdminAboutInfo(AppInfo):
    versionLatest: str
    api_port: int
    api_docs: bool
    db_type: str
    db_url: str | None = None
    default_group: str
    default_household: str
    build_id: str
    recipe_scraper_version: str


class CheckAppConfig(SporkModel):
    email_ready: bool
    oidc_ready: bool
    oidc_disabled: bool
    reverse_proxy_auth_ready: bool
    reverse_proxy_auth_disabled: bool
    base_url_set: bool
    is_up_to_date: bool
