def validate_locale(locale: str) -> bool:
    valid = {
        # CODE_GEN_ID: MESSAGE_LOCALES
        "en-US",
        # END: MESSAGE_LOCALES
    }

    return locale in valid
