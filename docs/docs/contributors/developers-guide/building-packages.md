# Building Packages

Each pull request merged into `main` cuts a release: a patch bump by default, or a minor bump with the `minor version` label. The `no release` label skips it. The release builds the Docker image and pushes it to `ghcr.io/roberte777/spork`. Every push to `main` also publishes the `nightly` tag.

## Python packages

To build Python packages locally for testing, use the [dev shell](starting-dev-server.md#prerequisites). Run `just py-package` to perform all the steps needed to build the package and a requirements file. To do it manually, run:
```sh
pushd frontend
yarnpkg install
yarnpkg generate
popd
rm -r spork/frontend
cp -a frontend/dist spork/frontend
uv build --out-dir dist
uv export --no-editable --no-emit-project --extra pgsql --format requirements-txt --output-file dist/dependencies.txt
cp dist/dependencies.txt dist/requirements.txt
SPORK_VERSION=$(python -c "import tomllib; print(tomllib.load(open('pyproject.toml', 'rb'))['project']['version'])")
echo "spork[pgsql]==${SPORK_VERSION} \\" >> dist/requirements.txt
pip hash dist/spork-${SPORK_VERSION}-py3-none-any.whl | tail -n1 | tr -d '\n' >> dist/requirements.txt
echo " \\" >> dist/requirements.txt
pip hash dist/spork-${SPORK_VERSION}.tar.gz | tail -n1 >> dist/requirements.txt
```

This writes two files. `dist/dependencies.txt` pins the dependencies alone, and `dist/requirements.txt` adds the package that was just built. The Docker image installs from both, so that a change to spork's own code does not rebuild the dependencies.

The Python package can be installed with all of its dependencies pinned to the versions tested by the developers with:
```sh
pip3 install -r dist/requirements.txt --find-links dist
```

To install with the latest but still compatible dependency versions, instead run `pip3 install dist/spork-$VERSION-py3-none-any.whl` (where `$VERSION` is the version of spork to install).

## Docker image
One way to build the Docker image is to run the following command in the project root directory:
```sh
docker build --tag spork:dev --file docker/Dockerfile --build-arg COMMIT=$(git rev-parse HEAD) .
```

The Docker image can be built from the pre-built Python packages with `just docker-build`. This is equivalent to:
```sh
docker build --tag spork:dev --file docker/Dockerfile --build-arg COMMIT=$(git rev-parse HEAD) --build-context packages=dist .
```
