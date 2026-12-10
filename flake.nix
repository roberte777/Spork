{
  description = "Spork development environment";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs =
    {
      nixpkgs,
      flake-utils,
      ...
    }:
    flake-utils.lib.eachDefaultSystem (
      system:
      let
        pkgs = import nixpkgs { inherit system; };
        inherit (pkgs) lib;

        # pyproject.toml requires 3.14; uv uses this interpreter and never downloads one
        python = pkgs.python314;

        packages = [
          python
          pkgs.uv
          pkgs.nodejs_26
          # frontend/package.json records this version in packageManager and devEngines
          pkgs.pnpm
          pkgs.just
          pkgs.git
          pkgs.semgrep
          # spec-driven change proposals: openspec/
          pkgs.openspec
          # local services: `just services`
          pkgs.process-compose
          pkgs.postgresql_17
          pkgs.mailpit
        ];

        shellHook = ''
          export UV_PYTHON="${python}/bin/python3"
          export UV_PYTHON_DOWNLOADS=never
          # Install from the committed lockfile; never re-resolve. The rolling
          # `exclude-newer` cooling window (pyproject [tool.uv]) would otherwise
          # make every uv command re-resolve and fail on in-window pins.
          export UV_FROZEN=1
          # Python packages in the shell (semgrep's dependencies) put their site-packages on
          # PYTHONPATH, which would shadow the versions locked in .venv. Their own executables
          # are wrapped and don't need it.
          unset PYTHONPATH
          # Use the pnpm above even when packageManager names another version
          export npm_config_manage_package_manager_versions=false

          ${lib.optionalString pkgs.stdenv.hostPlatform.isLinux ''
            # Wheels from PyPI expect the system C++ runtime and zlib
            export LD_LIBRARY_PATH="${
              lib.makeLibraryPath [
                pkgs.stdenv.cc.cc.lib
                pkgs.zlib
              ]
            }''${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
          ''}

          # Development defaults; a value already in the environment wins
          : "''${DEFAULT_GROUP:=Home}"
          : "''${DEFAULT_HOUSEHOLD:=Family}"
          : "''${PRODUCTION:=false}"
          : "''${API_PORT:=9000}"
          : "''${API_DOCS:=True}"
          : "''${TOKEN_TIME:=256}"
          : "''${SMTP_HOST:=localhost}"
          : "''${SMTP_PORT:=1025}"
          : "''${SMTP_FROM_NAME:=SporkDev}"
          : "''${SMTP_FROM_EMAIL:=spork@example.com}"
          : "''${SMTP_AUTH_STRATEGY:=NONE}"
          : "''${BASE_URL:=http://localhost:3000}"
          : "''${OPENSPEC_TELEMETRY:=0}"
          export DEFAULT_GROUP DEFAULT_HOUSEHOLD PRODUCTION API_PORT API_DOCS TOKEN_TIME \
            SMTP_HOST SMTP_PORT SMTP_FROM_NAME SMTP_FROM_EMAIL SMTP_AUTH_STRATEGY BASE_URL \
            OPENSPEC_TELEMETRY

          # Local overrides, read from the repository root
          _spork_root="$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
          for _spork_env in "$_spork_root/.dev.env" "$_spork_root/.env"; do
            if [ -f "$_spork_env" ]; then
              set -a
              . "$_spork_env"
              set +a
            fi
          done
          unset _spork_root _spork_env
        '';
      in
      {
        devShells = {
          default = pkgs.mkShell { inherit packages shellHook; };

          # Adds the Playwright browsers. Their version must match @playwright/test in tests/e2e.
          e2e = pkgs.mkShell {
            inherit packages;
            shellHook = shellHook + ''
              export PLAYWRIGHT_BROWSERS_PATH="${pkgs.playwright-driver.browsers}"
              export PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1
              export PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS=true
            '';
          };
        };

        formatter = pkgs.nixfmt;
      }
    );
}
