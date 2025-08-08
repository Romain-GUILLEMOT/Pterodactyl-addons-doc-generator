DEFAULT_REPO = "https://github.com/Romain-GUILLEMOT/Pterodactyl-Free-Addons.git"
DEFAULT_BASE = "1.0-develop"
DEFAULT_FEATURE = "minecraft-versions-changer"

IGNORE_PATTERNS = [
    r"(^|/)\.gitignore$",
    r"(^|/)\.dockerignore$",
    r"(^|/)Dockerfile(\..+)?$",
    r"(^|/)docker-compose(\..+)?\.ya?ml$",
    r"(^|/)\.env(\..+)?$",
    r"(^|/)README(\..+)?$",
    r"(^|/)LICENSE(\..+)?$",
    r"(^|/)CHANGELOG(\..+)?$",
    r"(^|/)\.gitattributes$",
    r"(^|/)\.editorconfig$",
]

API_ALWAYS_BEFORE = {
    "routes/api-client.php",
    "routes/api.php",
    "routes/api-route.php",
}

NO_NEWLINE_MARK = r"\\ No newline at end of file"
